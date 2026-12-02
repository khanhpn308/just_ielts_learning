"""Synthetic protocol, authorization and client checks against disposable P05 installations."""
import base64
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import timedelta
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
from itertools import count
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

import p05_http as p05
from p05_http import lab, srs

os.environ.update(P02_AUTH_URL=lab.auth_url, P02_REST_URL=lab.rest_url,
                  P02_ISSUER="http://p03-synthetic.invalid/auth")
sys.path.insert(0, str(lab.docs.parents[1] / "supabase/p06-1"))
import retrieval_mcp as mcp
from contract import OPERATIONS, TOOLS, wire
from gateway import Gateway as LegacyGateway

AUTO_ID = object()


@contextmanager
def serve(server):
    with server:
        worker = Thread(target=server.serve_forever)
        worker.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            worker.join()


class Client:
    def __init__(self, port, token=None, path=mcp.PATH):
        self.port, self.token, self.path = port, token, path
        self.session, self.version = None, None
        self.last_size = 0
        self.sequence = count(1)

    def send(self, body=None, *, method="POST", headers=None):
        fields = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
        for key, value in (("Authorization", "Bearer " + self.token if self.token else None),
                           ("Mcp-Session-Id", self.session), ("MCP-Protocol-Version", self.version)):
            if value is not None:
                fields[key] = value
        fields.update(headers or {})
        conn = HTTPConnection("127.0.0.1", self.port, timeout=18)
        try:
            conn.request(method, self.path, body if isinstance(body, bytes) else wire(body), fields)
            response = conn.getresponse()
            raw = response.read(mcp.ENVELOPE_LIMIT + 1)
            self.last_size = len(raw)
            assert self.last_size <= mcp.ENVELOPE_LIMIT
            return response.status, json.loads(raw) if raw else None, response.headers
        finally:
            conn.close()

    def message(self, method, params=None, request_id=AUTO_ID):
        if request_id is AUTO_ID:
            request_id = f"p06-{next(self.sequence)}"
        message = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            message["params"] = params
        if request_id is not None:
            message["id"] = request_id
        status, body, headers = self.send(message)
        if status == 200:
            assert body["id"] == request_id and body["jsonrpc"] == "2.0"
        return status, body, headers

    def init(self, offer=mcp.PROTOCOL):
        status, body, headers = self.message("initialize", {
            "protocolVersion": offer, "capabilities": {}, "clientInfo": {"name": "lab", "version": "1"},
        })
        if status == 200:
            self.version, self.session = body["result"]["protocolVersion"], headers["Mcp-Session-Id"]
            assert self.version == mcp.PROTOCOL and self.session
        return status, body

    def ready(self):
        assert self.init()[0] == 200
        assert self.message("notifications/initialized", request_id=None)[:2] == (202, None)
        return self

    def call(self, name, args=None):
        status, body, _ = self.message("tools/call", {"name": name, "arguments": args if args is not None else {}})
        assert status == 200
        if "error" in body:
            return body["error"]
        result = body["result"]
        data = result["structuredContent"]
        assert len(result["content"]) == 1 and result["content"][0]["type"] == "text"
        assert json.loads(result["content"][0]["text"]) == data
        assert result["isError"] == (data["status"] == "REJECTED")
        assert "CANARY-UNRELEASED-" not in json.dumps(result)
        assert not any(secret in json.dumps(result) for secret in lab.sensitive)
        return data


def codex_probe(client, session, receipt):
    if not shutil.which("codex"):
        print("CODEX BLOCKED executable unavailable", flush=True)
        return
    version = subprocess.run(["codex", "--version"], capture_output=True, text=True, check=True).stdout.strip()
    print("CODEX", version, flush=True)
    requested = ["get_due_reviews", "get_my_profile", "get_session_summary", "get_event_receipt"]
    prompt = (
        "Use only the configured p061 MCP server. Call each of these four read tools once and report only the "
        "four tool names and whether each returned OK. These are disposable synthetic fixtures. Call "
        "get_due_reviews with empty arguments, get_my_profile with empty arguments, "
        f'get_session_summary with {{"filters":{{"session_id":"{session}"}}}}, and '
        f'get_event_receipt with {{"filters":{{"event_id":"{receipt}"}}}}. Do not use the shell.'
    )
    config = "mcp_servers.p061"
    with TemporaryDirectory(prefix="p061-codex-") as directory:
        try:
            run = subprocess.run([
                "codex", "exec", "--json", "--ephemeral", "--ignore-user-config", "--skip-git-repo-check",
                "--cd", directory, "--sandbox", "read-only",
                "-c", f'{config}.url="http://127.0.0.1:{client.port}{mcp.PATH}"',
                "-c", f'{config}.bearer_token_env_var="P061_CODEX_BEARER"',
                "-c", f"{config}.required=true",
                prompt,
            ], env=os.environ | {"P061_CODEX_BEARER": client.token}, capture_output=True, text=True, check=False, timeout=130)
        except subprocess.TimeoutExpired:
            print("CODEX BLOCKED runner timeout", flush=True)
            return
    completed = set()
    for line in run.stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        item = event.get("item", {})
        result = item.get("result")
        if isinstance(result, dict):
            value = result.get("structured_content") or result.get("structuredContent")
            if value is None:
                content = result.get("content", [])
                if content and content[0].get("type") == "text":
                    try:
                        value = json.loads(content[0]["text"])
                    except (KeyError, ValueError):
                        pass
        else:
            value = None
        if (event.get("type") == "item.completed" and item.get("type") == "mcp_tool_call"
                and item.get("server") == "p061" and item.get("status") == "completed"
                and isinstance(value, dict) and value.get("status") == "OK"
                and value.get("operation") == item.get("tool")):
            completed.add(item["tool"])
    if run.returncode == 0 and set(requested) <= completed:
        lab.check("actual authenticated Codex CLI finished all four P06.1 reads", True)
    else:
        combined = run.stdout + run.stderr
        diagnostics = [label for label, phrase in (
            ("authentication", "401"), ("network", "stream disconnected"),
            ("server startup", "MCP startup"), ("quota", "usage limit"),
            ("configuration", "configuration"), ("WSL sandbox", "bwrap"),
        ) if phrase.casefold() in combined.casefold()]
        print(f"CODEX BLOCKED rc={run.returncode} verified_calls={len(completed)} markers={diagnostics or ['unknown']}", flush=True)


def protocol(port, a, b):
    client = Client(port, a)
    code, init = client.init("2026-07-28")
    lab.check("P06.1 version fallback advertises only 2025-06-18",
              code == 200 and init["result"]["capabilities"] == {"tools": {}}
              and init["result"]["protocolVersion"] == "2025-06-18")
    lab.check("P06.1 discovery waits for initialized notification",
              client.message("tools/list")[1]["error"]["code"] == -32000)
    lab.check("P06.1 accepts initialized as empty HTTP 202",
              client.message("notifications/initialized", request_id=None)[:2] == (202, None))
    lab.check("P06.1 ping preserves numeric correlation",
              client.message("ping", request_id=9)[1] == {"jsonrpc": "2.0", "id": 9, "result": {}})
    discovered = client.message("tools/list")[1]["result"]["tools"]
    lab.check("P06.1 installs 16 closed self-contained schemas and a separate health tool",
              discovered == TOOLS and len(discovered) == 17 and '"$ref"' not in json.dumps(discovered)
              and all(tool["inputSchema"]["additionalProperties"] is False for tool in discovered))
    lab.check("P06.1 health uses an authenticated live connection", client.call("health_check") == {"status": "ok"})
    foreign = Client(port, b)
    foreign.session, foreign.version = client.session, client.version
    lab.check("P06.1 live learner cannot borrow another authorized MCP session", foreign.message("tools/list")[0] == 404)
    lab.check("P06.1 returns method not found for unknown RPC methods",
              client.message("resources/list")[1]["error"]["code"] == -32601)
    for name in ("submit_learning_events", "save_session", "start_session", "resume_session",
                 "submit_review", "record_error", "admin"):
        assert client.call(name)["code"] == -32602
    lab.check("P06.1 rejects disabled tools", True)
    for body in (b'{"method":"ping","method":"tools/list"}', b'{"x":"\xff"}',
                 b'{"x":"\\ud800"}', b'{"x":NaN}', b'\xef\xbb\xbf{}'):
        assert client.send(body)[1]["error"]["code"] == -32700
    lab.check("P06.1 rejects duplicate members, invalid UTF-8 and non-JSON values", True)
    for body in ([], {"jsonrpc": "2.0", "id": None, "method": "ping"},
                 {"jsonrpc": "2.0", "id": True, "method": "ping"}, {"jsonrpc": "2.0", "method": "ping", "params": []}):
        assert client.send(body)[1]["error"]["code"] == -32600
    lab.check("P06.1 rejects invalid JSON-RPC messages and batches", True)
    for headers, status in (({"Host": "foreign.invalid"}, 403), ({"Origin": "https://foreign.invalid"}, 403),
                            ({"Accept": "application/json, text/event-stream;q=0"}, 406),
                            ({"MCP-Protocol-Version": "2025-11-25"}, 400)):
        assert client.send({"jsonrpc": "2.0", "id": 0, "method": "ping"}, headers=headers)[0] == status
    assert client.send(method="OPTIONS", headers={"Origin": "https://foreign.invalid"})[0] == 403
    lab.check("P06.1 rejects untrusted Origin and Host, wrong Accept and unsupported version headers", True)
    lab.check("P06.1 bounds raw request and declines optional SSE",
              client.send(b" " * (mcp.REQUEST_LIMIT + 1))[0] == 413 and client.send(method="GET")[0] == 405)
    for name, args in (
        ("get_due_reviews", {"owner_id": srs.uid()}),
        ("get_due_reviews", {"Authorization": "Bearer test"}),
        ("get_due_reviews", {"filters": {"owner_id": srs.uid()}}),
        ("get_due_reviews", {"filters": {"as_of": "2025-02-30"}}),
        ("get_due_reviews", {"filters": {"as_of": "9999-01-01"}}),
        ("get_due_reviews", {"limit": 51}),
        ("get_due_reviews", {"limit": 1.0}),
        ("get_due_reviews", {"cursor": "a." + "a" * 43 + "\n"}),
        ("get_due_reviews", []),
        ("get_event_receipt", {"filters": {"event_id": srs.uid().upper()}}),
        ("get_item_state", {"filters": {"entry_keys": ["界" * 500 + "|noun|x"]}}),
        ("get_item_state", {"filters": {"entry_keys": [f'{i:02}' + '"' * 990 + "|n|x" for i in range(20)]}}),
        ("get_item_state", {"filters": {"entry_keys": ["test|noun|x"]}, "limit": 1}),
        ("get_review_history", {"filters": {"from": "2025-03-01"}}),
        ("get_progress_summary", {"filters": {"from": "2025-03-02", "to": "2025-03-01"}}),
        ("get_recent_vocabulary", {"filters": p05.DATES | {"period": "today"}}),
        ("get_learning_roadmap", {"filters": {"track_id": "one", "section": "topics"}}),
    ):
        assert client.call(name, args)["code"] == -32602, name
    lab.check("P06.1 enforces filters, calendar windows, byte limits, UUID, exact key and page shapes", True)
    disposable = Client(port, a).ready()
    lab.check("P06.1 closes sessions by DELETE and rejects subsequent calls",
              disposable.send(method="DELETE")[0] == 204 and disposable.message("tools/list")[0] == 404)
    return client


def check_auth(port, a, b, owner_a, test_client):
    foreign_config = dict(line.split("=", 1) for line in Path(lab.foreign_env).read_text().splitlines())
    foreign_token, _ = lab.token_for("A", lab.foreign_auth_url, foreign_config, "foreign P06")
    for label, token in (
        ("missing token", None),
        ("invalid token", a.rsplit(".", 1)[0] + "." + lab.b64(bytes(32))),
        ("expired token", lab.rewrite_claims(a, exp=int(time.time()) - 60)),
        ("wrong issuer", lab.rewrite_claims(a, iss="https://foreign.invalid/auth")),
        ("wrong audience", lab.rewrite_claims(a, aud="other")),
        ("anonymous identity", lab.rewrite_claims(a, is_anonymous=True)),
        ("missing native session", lab.rewrite_claims(a, session_id=srs.uid())),
        ("OAuth scope", lab.rewrite_claims(a, client_id=srs.uid())),
        ("foreign Auth installation", foreign_token),
    ):
        lab.check("P06.1 denies " + label, Client(port, token).init()[0] == 401)
    retired, _ = lab.token_for("B")
    retired_client = Client(port, retired).ready()
    segment = retired.split(".")[1]
    sid = json.loads(base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4)))["session_id"]
    auth_psql = lab.psql.copy()
    auth_psql[auth_psql.index("-U") + 1] = "supabase_admin"
    subprocess.run(auth_psql, input=f"delete from auth.sessions where id='{sid}';",
                   text=True, capture_output=True, check=True, timeout=10)
    lab.check("P06.1 rejects authenticated discovery after native session revocation",
              retired_client.message("tools/list")[0] == 401)
    lab.sql(f"delete from ielts_p05_private.read_permits where learner_id='{owner_a}' and operation='get_review_history'")
    try:
        lab.check("P06.1 discovery is installation-level and each call enforces its operation permit",
                  len(test_client.message("tools/list")[1]["result"]["tools"]) == 17
                  and test_client.call("get_review_history")["code"] == "PERMISSION_DENIED"
                  and test_client.call("get_my_profile")["status"] == "OK"
                  and p05.direct(a, p05.document("get_review_history"))[0] == 403)
    finally:
        lab.sql(f"insert into ielts_p05_private.read_permits values ('{owner_a}','get_review_history',true)")
    return foreign_token


def check_reads(port, client, a, b, fixture):
    session, second, group, introduced, receipt = fixture
    filters = {
        "get_due_reviews": {"as_of": p05.NEXT_DAY},
        "get_item_state": {"entry_keys": list(introduced)},
        "list_studied_items": {"session_id": second},
        "get_recent_vocabulary": {"session_id": session},
        "get_review_history": {"session_id": session},
        "get_frequently_forgotten_items": p05.DATES,
        "get_open_errors": {"session_id": session},
        "get_recurring_errors": p05.DATES,
        "get_error_history": {"group_id": group},
        "get_my_sessions": {"status": "all"},
        "get_session_summary": {"session_id": session},
        "get_learning_roadmap": {},
        "get_progress_summary": p05.DATES,
        "get_attempt_history": {"session_id": session},
        "get_my_profile": {},
        "get_event_receipt": {"event_id": receipt},
    }
    assert set(filters) == set(OPERATIONS)
    for name, values in filters.items():
        data = client.call(name, {"filters": values})
        lab.check(f"P06.1 matches direct P05 {name}", data == p05.query(a, name, values) and data["status"] == "OK")
    different = client.call("get_session_summary", {"filters": {"session_id": second}})["records"][0]
    exact = client.call("get_session_summary", {"filters": filters["get_session_summary"]})["records"][0]
    lab.check("P06.1 keeps same-day session UUIDs separate",
              exact["session_id"] != different["session_id"] and exact["local_date"] == different["local_date"])
    outsider = Client(port, b).ready()
    lab.check("P06.1 foreign item, session and receipt reveal no owner data",
              not any(row["found"] for row in outsider.call("get_item_state", {"filters": filters["get_item_state"]})["records"])
              and not outsider.call("get_session_summary", {"filters": filters["get_session_summary"]})["records"]
              and not outsider.call("get_event_receipt", {"filters": filters["get_event_receipt"]})["records"]
              and outsider.call("get_my_profile")["records"] != client.call("get_my_profile")["records"])
    lab.check("P06.1 large-page permission remains in P05",
              outsider.call("get_due_reviews", {"limit": 51, "large_page": True})["code"] == "LIMIT_EXCEEDED")
    with serve(HTTPServer(("127.0.0.1", 0), LegacyGateway)) as legacy:
        old = Client(legacy, a, "/mcp")
        shapes = {"get_my_profile": ({}, {}),
                  "get_event_receipt": ({"event_id": receipt}, {"requested_event_id": receipt})}
        for name, (arguments, upstream) in shapes.items():
            status, response, _ = old.message("tools/call", {"name": name, "arguments": arguments})
            legacy_result = response["result"]
            expected = lab.rpc(name, upstream, a, "ielts_p02_api")[1]
            current = client.call(name, {"filters": arguments})["records"][0]
            assert status == 200 and set(legacy_result) == {"content"}
            assert json.loads(legacy_result["content"][0]["text"]) == expected
            assert set(expected) < set(current)
        lab.check("P06.1 preserves live legacy text-only profile and receipt field sets", True)
    return outsider, filters["get_due_reviews"]


def pagination(client, outsider, foreign_token, a, owner_a, filters):
    name = "get_due_reviews"
    arguments = {"limit": 1, "filters": filters}
    one = client.call(name, arguments)
    cursor = one["next_cursor"]
    continued = arguments | {"cursor": cursor}
    two = client.call(name, continued)
    lab.check("P06.1 preserves opaque cursor, counts and snapshot revision across pages",
              one["has_more"] and cursor and one["revision"] == two["revision"]
              and one["records"] != two["records"] and one["total_matching"] == two["total_matching"])
    assert client.call(name, arguments | {"cursor": "A." + "A" * 43})["code"] == "INVALID_CURSOR"
    assert outsider.call(name, continued)["code"] == "INVALID_CURSOR"
    assert client.call(name, continued | {"limit": 2})["code"] == "INVALID_CURSOR"
    assert client.call(name, continued | {"filters": {"as_of": "2025-03-03"}})["code"] == "INVALID_CURSOR"
    assert client.call("get_my_sessions", {"limit": 1, "cursor": cursor})["code"] == "INVALID_CURSOR"
    foreign = os.environ["P06_FOREIGN_REST_URL"] + "/rpc/retrieve_v1"
    document = {"request": p05.document(name, filters, limit=1, cursor=cursor)}
    headers = {"Content-Profile": p05.API}
    lab.check("P06.1 cross-installation cursor denied by independent P05 signer and owner scope",
              lab.request(foreign, document, foreign_token, headers)[1]["code"] == "INVALID_CURSOR"
              and lab.request(foreign, document, a, headers)[0] in (401, 403))
    before = p05.history_hash()
    event = srs.event("SESSION_OPENED", srs.revision(owner_a), srs.OPEN, srs.uid(), p05.DAY + timedelta(seconds=40),
                      policy_version="p03-synthetic-v1")
    event["session_id"] = event["event_id"]
    lab.allowed(owner_a, a, srs.batch(event))
    after_fixture = p05.history_hash()
    stale = client.call(name, continued)
    lab.check("P06.1 returns stale cursor with current revision and explicit refresh requirement",
              stale == {"version": p05.VERSION, "status": "REJECTED", "code": "STALE_CURSOR",
                        "refresh_required": True, "revision": one["revision"] + 1}
              and before != after_fixture and p05.history_hash() == after_fixture)


def byte_pages(client, a, owner, fixture):
    session, _, group, _, _ = fixture
    practice = p05.records(a, "get_attempt_history", {"session_id": session})[0]
    revision = srs.revision(owner)
    resumed = srs.event("SESSION_RESUMED", revision, {}, session,
                        p05.DAY + timedelta(seconds=21), policy_version="p03-synthetic-v1")
    procedure = '界"' * 500
    events = [resumed]
    for index in range(37):
        payload = {
            "group_id": group, "error_id": srs.uid(), "error_signature": "reading:p05-scope",
            "signature_version": "p03-synthetic-category-v1", "skill": "reading", "category": "p05-scope",
            "observed_evidence": "CANARY-UNRELEASED-LARGE", "attempt_id": practice["attempt_id"],
            "attempt_item_id": "Q1", "correction_procedure": procedure,
            "suspected_cause": procedure, "original_answer": "CANARY-UNRELEASED-ANSWER-P06",
        }
        event = srs.event("ERROR_OBSERVED", revision + index + 1, payload, session,
                          p05.DAY + timedelta(seconds=22), policy_version="p03-synthetic-v1",
                          source={"ref_kind": "user_material", "user_material_id": "P05-PRACTICE-FIXTURE",
                                  "verification": "provisional", "evidence_locator": "fixture/p05-practice"})
        events.append(event)
    for start in range(0, len(events), 19):
        lab.allowed(owner, a, srs.batch(*events[start:start + 19]))
    before = p05.history_hash()
    args = {"filters": {"group_id": group}, "limit": 50}
    first = client.call("get_error_history", args)
    assert first["has_more"] and first["byte_budget"] == 65536 and 0 < first["returned_count"] < 39
    assert any(record["remedy"] == procedure for record in first["records"])
    page = first
    ids = [row["error_id"] for row in page["records"]]
    while page["has_more"]:
        page = client.call("get_error_history", args | {"cursor": page["next_cursor"]})
        assert page["revision"] == first["revision"] and page["returned_count"] > 0
        ids.extend(row["error_id"] for row in page["records"])
        assert len(ids) <= 39
    lab.check("P06.1 forwards a real byte-limited error page with maximum-length multibyte fields and continuation",
              len(ids) == len(set(ids)) == 39 and p05.history_hash() == before)


class Fault(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        self.server.paths.append((self.path, self.headers.get("Authorization") is not None))
        if self.path == "/rpc/p06_live_session":
            body, status = b"true", 200
        else:
            body, status = self.server.response
        self.send_response(status)
        if status == 307:
            self.send_header("Location", f"http://127.0.0.1:{self.server.server_port}/capture")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def upstream_faults(client):
    actual = mcp.REST
    subprocess.run(lab.compose + ["stop", "retrieval"], check=True, capture_output=True, timeout=20)
    try:
        status, body, _ = client.message("tools/list")
        lab.check("P06.1 discovery fails closed during actual PostgREST outage",
                  status == 502 and body["error"] == "UPSTREAM_UNAVAILABLE")
    finally:
        subprocess.run(lab.compose + ["up", "-d", "retrieval"], check=True, capture_output=True, timeout=20)
    fault = HTTPServer(("127.0.0.1", 0), Fault)
    fault.paths = []
    try:
        with serve(fault) as port:
            mcp.REST = f"http://127.0.0.1:{port}"
            for label, body, status, expected in (
                ("redirect", b"", 307, "UPSTREAM_UNAVAILABLE"),
                ("large body", b" " * (mcp.UPSTREAM_LIMIT + 1), 200, "RESPONSE_SIZE_LIMIT"),
                ("malformed response", b'{"throw":"SYNTHETIC-SENSITIVE"', 200, "INVALID_UPSTREAM_RESPONSE"),
                ("unrecognized shape", b'{"secret":"SYNTHETIC-SENSITIVE"}', 200, "INVALID_UPSTREAM_RESPONSE"),
                ("timeout", b'{"code":"57014","message":"SYNTHETIC-SENSITIVE"}', 500, "UPSTREAM_TIMEOUT"),
            ):
                fault.response = body, status
                lab.check("P06.1 bounds and sanitizes injected " + label,
                          client.call("get_my_profile") == {"status": "REJECTED", "code": expected})
            rejection = {"version": p05.VERSION, "status": "REJECTED", "code": "BYTE_BUDGET_EXCEEDED"}
            fault.response = wire(rejection), 200
            lab.check("P06.1 preserves a P05 byte-budget rejection as a versioned tool error",
                      client.call("get_my_profile") == rejection)
            lab.check("P06.1 POST redirect never forwards the bearer to the target",
                      all(path != "/capture" for path, _ in fault.paths))
    finally:
        mcp.REST = actual


def check_learning_context(a, b, session):
    """S03 candidate uses one bounded owner-scoped RPC, with no learning writes."""
    before = p05.history_hash()

    def context(token, intent, scope=None):
        status, result = p05.rpc("get_learning_context_v1",
                                 {"request": {"intent": intent, "scope": scope or {}}}, token)
        assert status == 200
        assert result["operation"] == "get_learning_context"
        assert result["logical_learner_reads"] == 1 and result["write_performed"] is False
        assert all(v["revision"] == result["revision"] for v in result["sections"].values())
        return result

    for intent, expected in (
        ("profile", {"profile"}), ("progress", {"progress"}), ("review_due", {"due_reviews"}),
        ("errors", {"errors"}), ("history", {"sessions"}), ("vocabulary_history", {"lexical_history"}),
        ("assessment_history", {"assessments"}),
    ):
        result = context(a, intent)
        lab.check("S03 scoped context " + intent,
                  set(result["sections"]) == expected and result["internal_p05_calls"] == (1 if intent=="profile" else 2))
    due = context(a, "review_due", {"include_errors": True})
    lab.check("S03 combined due and error context uses one RPC",
              set(due["sections"]) == {"due_reviews", "errors"} and due["internal_p05_calls"] == 3)
    own = context(a, "resume", {"session_id": session})
    foreign = context(b, "resume", {"session_id": session})
    lab.check("S03 exact checkpoint preserves owner isolation",
              len(own["sections"]["checkpoint"]["records"]) == 1
              and foreign["sections"]["checkpoint"]["records"] == [])
    for request in ({"intent": "learn"}, {"intent": "review_due", "scope": {"owner_id": session}},
                    {"intent": "profile", "scope": {"session_id": session}}):
        status, _ = p05.rpc("get_learning_context_v1", {"request": request}, a)
        lab.check("S03 rejects unsupported intent or scope", status >= 400)
    lab.check("S03 read preserves all learner relation hashes", p05.history_hash() == before)


def main():
    a, owner_a = lab.token_for("A")
    b, owner_b = lab.token_for("B")
    for _ in range(40):
        try:
            if p05.direct(a, p05.document("get_my_profile"))[0] == 200:
                break
        except OSError:
            pass
        time.sleep(.25)
    fixture = p05.canonical_fixture(a, owner_a)
    check_learning_context(a, b, fixture[0])
    before = p05.history_hash()
    revisions_before = srs.revision(owner_a), srs.revision(owner_b)
    with serve(mcp.Server(0)) as port:
        client = protocol(port, a, b)
        foreign_token = check_auth(port, a, b, owner_a, client)
        outsider, filters = check_reads(port, client, a, b, fixture)
        if os.environ.get("P06_CODEX") == "1":
            codex_probe(client, fixture[0], fixture[4])
        after = p05.history_hash()
        revisions_after = srs.revision(owner_a), srs.revision(owner_b)
        lab.check("P06.1 owner revisions and 18 projection and ledger hashes match after protocol and client reads",
                  after == before and revisions_after == revisions_before)
        print("INTEGRITY owner revisions", *revisions_after,
              "before", hashlib.sha256(wire(before)).hexdigest(),
              "after", hashlib.sha256(wire(after)).hexdigest(), flush=True)
        pagination(client, outsider, foreign_token, a, owner_a, filters)
        byte_pages(client, a, owner_a, fixture)
        if os.environ.get("P06_TUTOR") == "1":
            sys.path.insert(0, str(lab.docs.parents[1] / "tutor/p06-2"))
            from integration import verify
            tutor_a, tutor_owner_a = lab.token_for("A")
            tutor_b, tutor_owner_b = lab.token_for("B")
            assert (tutor_owner_a, tutor_owner_b) == (owner_a, owner_b)
            verify(Client(port, tutor_a).ready(), Client(port, tutor_b).ready(),
                   p05, fixture, tutor_b, tutor_owner_a, tutor_owner_b)
        before_faults = p05.history_hash()
        upstream_faults(client)
        lab.check("P06.1 error paths leave authoritative learning hashes unchanged", p05.history_hash() == before_faults)
    logs = subprocess.run(lab.compose + ["logs", "--no-color"], capture_output=True, check=True, timeout=10).stdout
    lab.check("P06.1 service logs omit test credentials and private fixture canaries",
              all(value.encode() not in logs for value in [*lab.sensitive, "CANARY-UNRELEASED-"]))


if __name__ == "__main__":
    main()
