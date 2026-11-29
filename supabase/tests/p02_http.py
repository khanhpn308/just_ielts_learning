"""Synthetic provisioning and black-box HTTP checks. Never print credential material."""

import base64
import hashlib
import hmac
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

AUTH = "http://127.0.0.1:55421"
GATEWAY = "http://127.0.0.1:55422/mcp"
EMAILS = ["p02-a@example.invalid", "p02-b@example.invalid"]
EVENTS = [f"00000000-0000-4000-8000-{n:012}" for n in (1, 2)]
TOOLS = {"health_check", "get_my_profile", "get_event_receipt"}
ENV_FILE = Path(sys.argv[1])
MODE = sys.argv[2]
if MODE == "provision" and len(sys.argv) == 4:
    AUTH = f"http://127.0.0.1:{int(sys.argv[3])}"
SECRETS = dict(line.split("=", 1) for line in ENV_FILE.read_text().splitlines())
SENSITIVE = [*SECRETS.values(), *EMAILS, "P02-PRIVATE-PAYLOAD-CANARY"]
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def check(name, outcome, expected):
    if outcome != expected:
        raise AssertionError(f"{name}: unexpected result")
    print(f"PASS {name}", flush=True)


def request(url, data=None, token=None, method=None, headers=None):
    headers = (headers or {}).copy()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if data is not None:
        headers["Content-Type"] = "application/json"
        data = data if isinstance(data, bytes) else json.dumps(data).encode()
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with OPENER.open(req, timeout=6) as response:
            raw, status = response.read(65536), response.status
    except urllib.error.HTTPError as error:
        raw, status = error.read(65536), error.code
    return status, json.loads(raw) if raw else None


def ready(url, expected=200):
    for _ in range(60):
        try:
            status, _ = request(url)
            if status == expected:
                return
        except (OSError, ValueError):
            pass
        time.sleep(1)
    raise RuntimeError("isolated service did not become ready")


def b64(value):
    return base64.urlsafe_b64encode(value).decode().rstrip("=")


def claims_of(token):
    encoded = token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)))


def sign(claims, key):
    message = b64(b'{"alg":"HS256","typ":"JWT"}') + "." + b64(json.dumps(claims).encode())
    return message + "." + b64(hmac.digest(key.encode(), message.encode(), hashlib.sha256))


def provision():
    ready(AUTH + "/health")
    admin = sign({"role": "service_role", "iss": AUTH, "exp": int(time.time()) + 60},
                 SECRETS["P02_JWT_SECRET"])
    ENV_FILE.with_name("secret-canaries.txt").write_text(admin + "\n")
    for email, learner in zip(EMAILS, ("A", "B")):
        params = {"email": email, "password": SECRETS[f"P02_LEARNER_{learner}_PASSWORD"], "email_confirm": True}
        status, _ = request(AUTH + "/admin/users", params, admin)
        if status not in (200, 201):
            raise AssertionError(f"Auth admin provisioning returned HTTP {status}")
    print("PASS Auth admin provisioned two synthetic users", flush=True)


def login(index, password=None):
    return request(AUTH + "/token?grant_type=password", {
        "email": EMAILS[index],
        "password": password if password is not None else SECRETS[f"P02_LEARNER_{'AB'[index]}_PASSWORD"],
    })


def mcp(token, method, params=None, headers=None):
    status, data = request(GATEWAY, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
                           token, headers=headers)
    assert all(secret not in json.dumps(data) for secret in SENSITIVE)
    return status, data


def invoke(token, name, args=None):
    return mcp(token, "tools/call", {"name": name, "arguments": args or {}})


def content(response):
    status, data = response
    assert status == 200 and "result" in data
    return json.loads(data["result"]["content"][0]["text"])


def save_for_log_check(*values):
    with ENV_FILE.with_name("secret-canaries.txt").open("a") as file:
        for value in values:
            file.write(value + "\n")


def internal():
    endpoint = "http://rest:3000"
    ready(endpoint + "/rpc/get_my_profile", 401)
    checks = [
        ("private schema", "/learner_profiles", {"Accept-Profile": "learner_private"}, 406),
        ("anonymous internal RPC", "/rpc/get_my_profile", {}, 401),
        ("unauthorized internal function", "/rpc/set_config", {}, 404),
        ("public schema", "/", {"Accept-Profile": "public"}, 406),
    ]
    for name, path, headers, expected in checks:
        check(name, request(endpoint + path, headers=headers)[0], expected)


def internal_authenticated():
    token_a, token_b = json.load(sys.stdin)
    endpoint = "http://rest:3000"
    tokens = (token_a, token_b)
    for index, token in enumerate(tokens):
        receipt = "/rpc/get_event_receipt"
        check("internal authenticated own RPC", request(endpoint + receipt,
              {"requested_event_id": EVENTS[index]}, token)[1]["event_id"], EVENTS[index])
        check("internal authenticated cross-owner RPC", request(endpoint + receipt,
              {"requested_event_id": EVENTS[1 - index]}, token), (200, None))
        owner = claims_of(token)["sub"]
        other_owner = claims_of(tokens[1 - index])["sub"]
        rows = endpoint + "/learning_events"
        other_rows = rows + "?learner_id=eq." + other_owner
        headers = {"Accept-Profile": "learner_private", "Content-Profile": "learner_private"}
        for name, method, url, data in (
            ("cross-owner SELECT", "GET", other_rows, None),
            ("cross-owner INSERT", "POST", rows, {"learner_id": other_owner}),
            ("cross-owner UPDATE", "PATCH", other_rows, {"expected_revision": 1}),
            ("cross-owner DELETE", "DELETE", other_rows, None),
            ("ownership reassignment", "PATCH", rows + "?learner_id=eq." + owner, {"learner_id": other_owner}),
        ):
            check(f"internal learner {'AB'[index]} {name} denied by schema exposure",
                  request(url, data, token, method, headers)[0], 406)
        check("internal authenticated unknown RPC",
              request(endpoint + "/rpc/set_config", {}, token)[0], 404)
        check("internal authenticated forged role/identity headers",
              request(endpoint + receipt, {"requested_event_id": EVENTS[1 - index]}, token,
                      headers={"X-Role": "service_role", "X-Learner-Id": claims_of(token_b)["sub"]}), (200, None))


def codex_probe(token):
    with tempfile.TemporaryDirectory(dir=ENV_FILE.parent) as scratch:
        config = Path(scratch, "config.toml")
        config.write_text(f"""
[mcp_servers.ielts_p02]
url = "{GATEWAY}"
bearer_token_env_var = "P02_CODEX_TOKEN"
required = true
startup_timeout_sec = 12
""")
        # Separate CLI app-server with no existing configuration, login, tools, or model turns.
        env = os.environ | {"CODEX_HOME": scratch, "P02_CODEX_TOKEN": token}
        with subprocess.Popen(["codex", "app-server"], env=env, cwd=scratch,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, text=True, bufsize=1) as process:
            responses = queue.Queue()

            def collect():
                for line in process.stdout:
                    responses.put(json.loads(line))

            threading.Thread(target=collect, daemon=True).start()
            serial = 0

            def send(method, params=None, notifications=False):
                nonlocal serial
                serial += 1
                message = {"method": method}
                if not notifications:
                    message |= {"id": serial, "params": params or {}}
                process.stdin.write(json.dumps(message) + "\n")
                process.stdin.flush()
                if notifications:
                    return None
                deadline = time.monotonic() + 25
                while time.monotonic() < deadline:
                    reply = responses.get(timeout=max(0.1, deadline - time.monotonic()))
                    if reply.get("id") == serial:
                        return reply
                raise RuntimeError(f"Codex did not respond to {method}")

            try:
                initialized = send("initialize", {"clientInfo": {"name": "ielts_p02_test", "version": "0.1.0"},
                                                  "capabilities": {"experimentalApi": True}})
                assert "result" in initialized
                send("initialized", notifications=True)
                thread = send("thread/start", {"cwd": scratch, "ephemeral": True})
                assert "result" in thread, "Codex could not start a local thread"
                thread_id = thread["result"]["thread"]["id"]
                inventory = send("mcpServerStatus/list", {"serverName": "ielts_p02", "threadId": thread_id})
                tools = inventory["result"]["data"][0]["tools"]
                check("Codex discovery exposes exactly the three read tools", set(tools), TOOLS)

                def call(tool, args=None):
                    return send("mcpServer/tool/call", {
                        "threadId": thread_id, "server": "ielts_p02", "tool": tool, "arguments": args or {},
                    })

                def value(reply):
                    return json.loads(reply["result"]["content"][0]["text"])

                check("Codex authenticated learner A profile", value(call("get_my_profile"))["timezone"],
                      "Asia/Ho_Chi_Minh")
                check("Codex authenticated learner A receipt",
                      value(call("get_event_receipt", {"event_id": EVENTS[0]}))["event_id"], EVENTS[0])
                check("Codex cross-owner receipt hidden",
                      value(call("get_event_receipt", {"event_id": EVENTS[1]})), None)
                rejected = call("execute_sql")
                check("Codex administrative operation denied",
                      "error" in rejected or rejected.get("result", {}).get("isError") is True, True)
            finally:
                process.terminate()


def run_http():
    status, a = login(0)
    check("learner A password sign-in", status, 200)
    status, b = login(1)
    check("learner B password sign-in", status, 200)
    tokens = [a["access_token"], b["access_token"]]
    claim_a, claim_b = map(claims_of, tokens)
    SENSITIVE.extend(tokens + [a["refresh_token"], b["refresh_token"], claim_a["sub"], claim_b["sub"]])
    save_for_log_check(*SENSITIVE)
    check("distinct verified subjects and sessions", (
        claim_a["sub"] != claim_b["sub"] and claim_a["session_id"] != claim_b["session_id"]
    ), True)
    check("wrong password", login(0, "synthetic-invalid-password")[0], 400)
    for body in ({}, {"email": "p02-disabled@example.invalid", "password": "not-registered"}):
        check("public/anonymous signup disabled", request(AUTH + "/signup", body)[0], 422)
    check("gateway missing authentication", mcp(None, "tools/list")[0], 401)
    check("gateway malformed authentication", mcp("invalid", "tools/list")[0], 401)
    signer = SECRETS["P02_JWT_SECRET"]
    bad_tokens = [
        ("invalid signature", sign(claim_a, "incorrect-test-key")),
        ("expired JWT", sign(claim_a | {"exp": int(time.time()) - 60}, signer)),
        ("wrong signed issuer", sign(claim_a | {"iss": "https://other.invalid"}, signer)),
        ("wrong signed audience", sign(claim_a | {"aud": "other"}, signer)),
        ("signed administrative role", sign(claim_a | {"role": "service_role"}, signer)),
        ("signed anonymous claim", sign(claim_a | {"is_anonymous": True}, signer)),
    ]
    head, _, signature = tokens[0].split(".")
    modified = b64(json.dumps(claim_a | {"sub": claim_b["sub"]}).encode())
    bad_tokens.append(("modified subject with original signature", f"{head}.{modified}.{signature}"))
    for name, token in bad_tokens:
        save_for_log_check(token)
        check(name, mcp(token, "tools/list")[0], 401)

    for index, (token, timezone) in enumerate(zip(
        tokens, ("Asia/Ho_Chi_Minh", "Pacific/Auckland"),
    )):
        learner = "AB"[index]
        status, listing = mcp(token, "tools/list")
        check(f"learner {learner} operation discovery", (status, {x["name"] for x in listing["result"]["tools"]}),
              (200, TOOLS))
        check(f"learner {learner} health", content(invoke(token, "health_check")), {"status": "ok"})
        profile = content(invoke(token, "get_my_profile"))
        check(f"learner {learner} bounded profile", profile,
              {"timezone": timezone, "target_band": 7.5 + 0.5 * index, "revision": 1})
        receipt = content(invoke(token, "get_event_receipt", {"event_id": EVENTS[index]}))
        check(f"learner {learner} bounded receipt",
              (receipt["event_id"], set(receipt)),
              (EVENTS[index], {"event_id", "batch_id", "commit_sequence", "committed_revision",
                               "payload_hash", "received_at"}))
        check(f"learner {learner} cross-owner read", content(invoke(
            token, "get_event_receipt", {"event_id": EVENTS[1 - index]})), None)
        check(f"learner {learner} unknown receipt", content(invoke(
            token, "get_event_receipt", {"event_id": "00000000-0000-4000-8000-000000000099"})), None)
        for tool in ("insert", "update", "delete", "execute_sql", "set_role", "set_config",
                     "update_ledger", "delete_ledger", "create_table"):
            check(f"learner {learner} {tool} denied", invoke(token, tool)[1]["error"]["code"], -32602)

    # Force identity changes on a single-connection PostgREST pool.
    for i in range(12):
        index = i % 2
        assert content(invoke(tokens[index], "get_event_receipt", {"event_id": EVENTS[1 - index]})) is None
        assert content(invoke(tokens[index], "get_event_receipt", {"event_id": EVENTS[index]}))["event_id"] == EVENTS[index]
    print("PASS 24 alternating reads on a one-connection PostgREST pool")

    subject_args = {"learner_id": claim_b["sub"]}
    check("forged learner_id rejected", invoke(tokens[0], "get_my_profile", subject_args)[1]["error"]["code"], -32602)
    status, _ = request(AUTH + "/user", {"data": subject_args | {"role": "service_role"}}, tokens[0], "PUT")
    check("user-editable metadata update", status, 200)
    status, refreshed = request(AUTH + "/token?grant_type=refresh_token",
                                {"refresh_token": a["refresh_token"]})
    check("learner refresh", status, 200)
    refreshed_a = refreshed["access_token"]
    SENSITIVE.extend([refreshed_a, refreshed["refresh_token"]])
    save_for_log_check(refreshed_a, refreshed["refresh_token"])
    check("refresh preserves subject and session", (
        claims_of(refreshed_a)["sub"], claims_of(refreshed_a)["session_id"],
    ), (claim_a["sub"], claim_a["session_id"]))
    check("refreshed user metadata cannot change owner", content(invoke(refreshed_a, "get_my_profile"))["timezone"],
          "Asia/Ho_Chi_Minh")
    check("SQL-looking UUID input stays inert", invoke(tokens[0], "get_event_receipt",
                                                       {"event_id": "00000000' OR 'x'='x"})[1]["error"]["code"], -32602)
    check("missing required event_id", invoke(tokens[0], "get_event_receipt")[1]["error"]["code"], -32602)
    check("body size bound", request(GATEWAY, b"x" * 2049, tokens[0])[0], 413)
    check("malformed JSON", request(GATEWAY, b"{bad", tokens[0])[0], 400)
    check("duplicate JSON keys", request(GATEWAY, b'{"id":1,"id":2}', tokens[0])[0], 400)
    check("untrusted browser origin", mcp(tokens[0], "tools/list", headers={"Origin": "https://other.invalid"})[0], 403)
    check("direct private-schema route", request(GATEWAY.replace("/mcp", "/rest/v1/learner_profiles"), {}, tokens[0])[0], 404)
    compose = ["docker", "compose", "-p", "ielts-p02", "--env-file", str(ENV_FILE),
               "-f", "supabase/p02/compose.yaml", "exec", "-T", "gateway", "python", "-c",
               Path(__file__).read_text(), "/dev/null", "internal-auth"]
    subprocess.run(compose, input=json.dumps(tokens), text=True, check=True)
    if MODE == "--codex":
        codex_probe(refreshed_a)

    check("logout A revokes session", request(AUTH + "/logout?scope=local", {}, refreshed_a)[0], 204)
    status, _ = request(AUTH + "/token?grant_type=refresh_token",
                        {"refresh_token": refreshed["refresh_token"]})
    if status not in (400, 401):
        raise AssertionError(f"Revoked refresh returned HTTP {status}")
    print("PASS revoked refresh token denied")
    check("B survives A logout", content(invoke(tokens[1], "get_my_profile"))["timezone"], "Pacific/Auckland")
    assert claims_of(refreshed_a)["exp"] > time.time()
    check("revoked A access token rejected by gateway before expiry", mcp(refreshed_a, "tools/list")[0], 401)


def check_ports():
    expected = {"5432/tcp": [], "3000/tcp": [],
                "9999/tcp": [{"HostIp": "127.0.0.1", "HostPort": "55421"}],
                "8080/tcp": [{"HostIp": "127.0.0.1", "HostPort": "55422"}]}
    for service, port in zip(("db", "rest", "auth", "gateway"), expected):
        result = subprocess.check_output(
            ["docker", "inspect", "--format", "{{json .NetworkSettings.Ports}}", f"ielts-p02-{service}-1"],
            text=True,
        )
        actual = {key: value for key, value in json.loads(result).items() if value}
        check(f"isolated {service} host port bindings", actual, {port: expected[port]} if expected[port] else {})


def check_logs():
    sensitive = ENV_FILE.with_name("secret-canaries.txt").read_text().splitlines()
    logs = ENV_FILE.with_name("containers.log").read_text()
    check("configured services logs omit tested credentials, identities and private payload", any(
        value in logs for value in sensitive if value
    ), False)


if MODE == "provision":
    provision()
elif MODE == "internal":
    internal()
elif MODE == "internal-auth":
    internal_authenticated()
elif MODE == "ports":
    check_ports()
elif MODE == "logs":
    check_logs()
elif MODE in ("--http", "--codex"):
    run_http()
else:
    raise SystemExit("Unknown P02 mode")
