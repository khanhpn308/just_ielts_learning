"""Actual pinned Codex app-server read probe on a synthetic P06.1 fixture.

No model turns. Only read-only calls through the existing retrieval MCP.
"""
import json
import os
from pathlib import Path
import queue
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
import time

import p06_1_mcp as fixture


def verify(client, session, receipt):
    with TemporaryDirectory(prefix="p066-codex-") as directory:
        path = Path(directory)
        (path / "config.toml").write_text(
            '[mcp_servers.p061]\n'
            f'url = "http://127.0.0.1:{client.port}{fixture.mcp.PATH}"\n'
            'bearer_token_env_var = "P066_SYNTHETIC_BEARER"\n'
            'required = true\nstartup_timeout_sec = 20\n')
        env = os.environ | {"CODEX_HOME": directory, "P066_SYNTHETIC_BEARER": client.token}
        with subprocess.Popen(["codex", "app-server"], env=env, cwd=directory,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, text=True, bufsize=1) as proc:
            replies = queue.Queue()

            def collect():
                for line in proc.stdout:
                    try:
                        replies.put(json.loads(line))
                    except ValueError:
                        continue
            Thread(target=collect, daemon=True).start()
            serial = 0

            def send(method, params=None, *, notification=False):
                nonlocal serial
                serial += 1
                message = {"method": method}
                if not notification:
                    message.update(id=serial, params=params or {})
                proc.stdin.write(json.dumps(message) + "\n")
                proc.stdin.flush()
                if notification:
                    return None
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline:
                    reply = replies.get(timeout=max(.1, deadline - time.monotonic()))
                    if reply.get("id") == serial:
                        if "result" not in reply:
                            raise RuntimeError("CODEX_PROTOCOL_RESPONSE_FAILED")
                        return reply["result"]
                raise TimeoutError("CODEX_PROTOCOL_TIMEOUT")

            try:
                send("initialize", {"clientInfo": {"name": "ielts_p066_test", "version": "1"},
                                    "capabilities": {"experimentalApi": True}})
                send("initialized", notification=True)
                thread_id = send("thread/start", {"cwd": directory, "ephemeral": True})["thread"]["id"]
                inventory = send("mcpServerStatus/list", {"serverName": "p061", "threadId": thread_id})
                discovered = inventory["data"][0]["tools"]
                expected = {row["name"] for row in fixture.TOOLS}
                fixture.lab.check("P066 Codex discovery exact P06.1 read registry",
                                  len(expected) == 17 and set(discovered) == expected)
                requests = {
                    "get_my_profile": {},
                    "get_session_summary": {"filters": {"session_id": session}},
                    "get_event_receipt": {"filters": {"event_id": receipt}},
                    "get_due_reviews": {"filters": {"as_of": fixture.p05.NEXT_DAY}},
                }
                for name, args in requests.items():
                    expected_value = client.call(name, args)
                    reply = send("mcpServer/tool/call", {"threadId": thread_id, "server": "p061",
                                 "tool": name, "arguments": args})
                    value = reply.get("structuredContent") or reply.get("structured_content")
                    if value is None:
                        value = json.loads(reply["content"][0]["text"])
                    fixture.lab.check("P066 Codex exact P06.1 read " + name,
                                      isinstance(value, dict) and value.get("status") == "OK"
                                      and value == expected_value)
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


if __name__ == "__main__":
    # Substitute only the optional client probe, not the historical fixtures,
    # authoritative read implementation or surrounding history assertions.
    fixture.codex_probe = verify
    os.environ["P06_CODEX"] = "1"
    fixture.main()
