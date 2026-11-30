"""Synthetic-only Gemini CLI connection and Gemini core read adapter probe."""
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

import p06_1_mcp as fixture


def verify_gemini(client, requests, *, cli_check=False):
    url = f"http://127.0.0.1:{client.port}{fixture.mcp.PATH}"
    with TemporaryDirectory(prefix="p066-gemini-") as directory:
        root = Path(directory)
        config = root / ".gemini"
        config.mkdir(mode=0o700)
        settings = {"mcpServers": {"p061": {"httpUrl": url,
                    "headers": {"Authorization": "Bearer " + client.token},
                    "trust": False, "timeout": 15000}},
                    "security": {"folderTrust": {"enabled": True}},
                    "general": {"enableAutoUpdate": False},
                    "telemetry": {"enabled": False}}
        path = config / "settings.json"
        path.touch(mode=0o600)
        path.write_text(json.dumps(settings))
        trust_file = config / "trustedFolders.json"
        trust_file.touch(mode=0o600)
        trust_file.write_text(json.dumps({str(root.resolve()): "TRUST_FOLDER"}))
        env = {"PATH": os.environ["PATH"], "HOME": directory,
               "GEMINI_CLI_TRUSTED_FOLDERS_PATH": str(trust_file),
               "GEMINI_CLI_HOME": directory, "CI": "true", "NO_COLOR": "1",
               "P066_SYNTHETIC_BEARER": client.token}
        if cli_check:
            print("CONTROL_PHASE gemini_cli_list", flush=True)
            result = subprocess.run(["gemini", "mcp", "list"], cwd=directory,
                                    env=env, capture_output=True, text=True, timeout=90)
            output = re.sub(r"\x1b\[[0-9;]*m", "", result.stdout + result.stderr)
            connected = any("p061:" in line and re.search(r"\bConnected\b", line)
                            for line in output.splitlines())
            if result.returncode != 0 or not connected:
                print("GEMINI_CLI_DIAGNOSTIC " + (
                    "nonzero_exit" if result.returncode != 0 else
                    "untrusted" if "untrusted" in output.lower() else
                    "no_servers" if "No MCP servers configured" in output else
                    "disconnected" if "Disconnected" in output else
                    "disabled" if "Disabled" in output else
                    "blocked" if "Blocked" in output else "unclassified"), flush=True)
            fixture.lab.check("Gemini CLI actual MCP connectivity", result.returncode == 0 and connected)
        print("CONTROL_PHASE gemini_core_read", flush=True)
        result = subprocess.run(["node", os.environ["P066_GEMINI_PROBE"]],
                                cwd=directory, env=env, capture_output=True, text=True,
                                input=json.dumps({"url": url, "tools": [t["name"] for t in fixture.TOOLS],
                                                  "requests": requests}), timeout=90)
        fixture.lab.check("Gemini core exact read registry and transport", result.returncode == 0)
        rows = [line.removeprefix("P066_RESULT ") for line in result.stdout.splitlines()
                if line.startswith("P066_RESULT ")]
        assert len(rows) == 1
        values = json.loads(rows[0])
        for label, name, args in requests:
            fixture.lab.check("Gemini core exact read " + label,
                              values[label] == client.call(name, args)
                              and values[label]["status"] == "OK")
        return values
