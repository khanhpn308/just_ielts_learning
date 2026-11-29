"""P06.1 loopback Streamable HTTP adapter for the P05 read profile."""
import hashlib
import http.client
import json
import os
import re
import secrets
import sys
import time
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request

from contract import (
    ARGUMENTS,
    INNER_LIMIT,
    STRUCTURED_LIMIT,
    TOOLS,
    request_for,
    validate_result,
    wire,
)
from jsonschema import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "p02"))
from gateway import AUTH_URL, UPSTREAM, authenticate, unique_keys

PROTOCOL = "2025-06-18"
INTERFACE = "retrieval-tools-v1"
PATH = "/mcp/retrieval-v1"
REQUEST_LIMIT = 40 * 1024
UPSTREAM_LIMIT = 64 * 1024
ENVELOPE_LIMIT = 200 * 1024
SESSION_TTL = 15 * 60
SESSION_LIMIT = 64
REST = os.environ["P05_REST_URL"]

for url, suffix in ((AUTH_URL, r"(?:/auth/v1)?"), (REST, "")):
    if not re.fullmatch(r"http://127[.]0[.]0[.]1:[0-9]{1,5}" + suffix, url):
        raise ValueError("upstream must be a fixed loopback HTTP endpoint")


class UpstreamFailure(Exception):
    pass


def reject_constant(_value):
    raise ValueError("non-JSON number")


def parse(raw):
    if raw.startswith(b"\xef\xbb\xbf"):
        raise ValueError("unexpected byte order mark")
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys, parse_constant=reject_constant)
    # Reject unpaired surrogates and overflowing floats even in unused metadata.
    wire(value)
    return value


def rpc(function, data, bearer, limit):
    request = Request(REST + "/rpc/" + function, wire(data), {
        "Authorization": bearer,
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Content-Profile": "ielts_p05_api",
    })
    try:
        with UPSTREAM.open(request, timeout=3) as response:
            if response.status != 200 or response.headers.get_content_type() != "application/json":
                raise UpstreamFailure("INVALID_UPSTREAM_RESPONSE")
            length = response.length
            if length is not None and length > limit:
                raise UpstreamFailure("RESPONSE_SIZE_LIMIT")
            raw = response.read(limit + 1)
            if length is not None and len(raw) != length:
                raise UpstreamFailure("INVALID_UPSTREAM_RESPONSE")
    except HTTPError as error:
        with error:
            if error.code == 401:
                raise UpstreamFailure("AUTHENTICATION_FAILED") from None
            if error.code == 403:
                raise UpstreamFailure("PERMISSION_DENIED") from None
            # Query cancellation from the fixed PostgREST listener has a stable SQLSTATE.
            if error.code in (500, 504):
                try:
                    detail = error.read(2049)
                    timed_out = len(detail) <= 2048 and parse(detail).get("code") == "57014"
                except TimeoutError:
                    timed_out = True
                except (ValueError, AttributeError, RecursionError):
                    timed_out = False
                except (OSError, http.client.HTTPException):
                    timed_out = False
                if timed_out or error.code == 504:
                    raise UpstreamFailure("UPSTREAM_TIMEOUT") from None
        raise UpstreamFailure("UPSTREAM_UNAVAILABLE") from None
    except (OSError, http.client.HTTPException) as error:
        code = ("UPSTREAM_TIMEOUT" if isinstance(error, TimeoutError)
                or isinstance(error, URLError) and isinstance(error.reason, TimeoutError)
                else "UPSTREAM_UNAVAILABLE")
        raise UpstreamFailure(code) from None
    if len(raw) > limit:
        raise UpstreamFailure("RESPONSE_SIZE_LIMIT")
    try:
        return parse(raw)
    except (ValueError, RecursionError):
        raise UpstreamFailure("INVALID_UPSTREAM_RESPONSE") from None


def result(document, data, is_error=False):
    return document | {"result": {
        "content": [{"type": "text", "text": wire(data).decode("utf-8")}],
        "structuredContent": data,
        "isError": is_error,
    }}


def failure(document, code):
    return result(document, {"status": "REJECTED", "code": code}, True)


@dataclass
class Session:
    credential_hash: bytes
    expires: float
    initialized: bool = False
    window: int = -1
    calls: int = 0

    def allow_call(self):
        window = int(time.monotonic() // 60)
        if window != self.window:
            self.window, self.calls = window, 0
        self.calls += 1
        return self.calls <= 120


def accepts(headers, target):
    for value in headers.get_all("Accept", []):
        for option in value.split(","):
            mime, *parameters = option.lower().split(";")
            if mime.strip() != target:
                continue
            weight = next((item.strip()[2:] for item in parameters if item.strip().startswith("q=")), "1")
            try:
                if 0 < float(weight) <= 1:
                    return True
            except ValueError:
                pass
    return False


def parameters(value, allowed):
    return not (value.keys() - allowed - {"_meta"}) and isinstance(value.get("_meta", {}), dict)


class Gateway(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, *_args):
        pass

    def handle(self):
        try:
            super().handle()
        except (OSError, http.client.HTTPException):
            pass

    def send_error(self, code, message=None, explain=None):
        self.reply(code, {"error": "HTTP_REQUEST_REJECTED"})

    def reply(self, status, data=None, *, session_id=None):
        body = b"" if data is None else wire(data)
        if len(body) > ENVELOPE_LIMIT:
            body = wire(failure({"jsonrpc": "2.0", "id": data["id"]}, "RESPONSE_SIZE_LIMIT"))
        self.send_response(status)
        if body:
            self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        if status == 401:
            self.send_header("WWW-Authenticate", "Bearer")
        if status == 405:
            self.send_header("Allow", "POST, DELETE")
        if session_id is not None:
            self.send_header("Mcp-Session-Id", session_id)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def http_error(self, status, code):
        return self.reply(status, {"error": code})

    def rpc_error(self, envelope, code, message, status=200):
        return self.reply(status, envelope | {"error": {"code": code, "message": message}})

    def parse_request(self):
        if not super().parse_request():
            return False
        expected = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get_all("Host") != [expected]:
            self.http_error(403, "HOST_DENIED")
            return False
        elif self.headers.get_all("Origin") not in (None, [f"http://{expected}"]):
            self.http_error(403, "ORIGIN_DENIED")
            return False
        return True

    def route(self):
        if self.path != PATH:
            self.http_error(404, "ROUTE_NOT_FOUND")
        elif self.headers.get_all("MCP-Protocol-Version") not in (None, [PROTOCOL]):
            self.http_error(400, "UNSUPPORTED_PROTOCOL_HEADER")
        else:
            return True
        return False

    def bearer(self):
        values = self.headers.get_all("Authorization", [])
        try:
            if len(values) == 1 and len(values[0]) <= 4096 and authenticate(values[0]):
                active = rpc("p06_live_session", {}, values[0], 16)
                if active is True:
                    return values[0]
                if active is not False:
                    raise UpstreamFailure("INVALID_UPSTREAM_RESPONSE")
        except UpstreamFailure as error:
            code = str(error)
            self.http_error({"AUTHENTICATION_FAILED": 401, "PERMISSION_DENIED": 403,
                             "UPSTREAM_TIMEOUT": 504}.get(code, 502), code)
            return None
        except (OSError, ValueError, AttributeError, RecursionError, http.client.HTTPException):
            self.http_error(502, "AUTHENTICATION_UNAVAILABLE")
            return None
        self.http_error(401, "AUTHENTICATION_FAILED")
        return None

    def session(self, bearer):
        values = self.headers.get_all("Mcp-Session-Id", [])
        if len(values) != 1:
            self.http_error(400, "MCP_SESSION_REQUIRED")
            return None, None
        key = values[0]
        session = self.server.sessions.get(key)
        if (session is None or session.expires <= time.monotonic()
                or not secrets.compare_digest(session.credential_hash, hashlib.sha256(bearer.encode()).digest())):
            self.http_error(404, "MCP_SESSION_NOT_FOUND")
            return None, None
        return key, session

    def do_GET(self):
        if self.route():
            self.http_error(405, "SSE_UNAVAILABLE")

    def do_DELETE(self):
        if self.route() and (bearer := self.bearer()):
            key, session = self.session(bearer)
            if session is not None:
                del self.server.sessions[key]
                self.reply(204)

    def message(self):
        lengths = self.headers.get_all("Content-Length", [])
        if (self.headers.get_all("Transfer-Encoding") or len(lengths) != 1
                or not re.fullmatch(r"[0-9]{1,9}", lengths[0])):
            self.http_error(400, "INVALID_HTTP_FRAMING")
            return None
        size = int(lengths[0])
        if size > REQUEST_LIMIT:
            self.http_error(413, "REQUEST_SIZE_LIMIT")
            return None
        if (len(self.headers.get_all("Content-Type", [])) != 1
                or self.headers.get_content_type() != "application/json"
                or self.headers.get_content_charset() not in (None, "utf-8")
                or self.headers.get_all("Content-Encoding")):
            self.http_error(415, "JSON_REQUIRED")
            return None
        if not all(accepts(self.headers, item) for item in ("application/json", "text/event-stream")):
            self.http_error(406, "MCP_ACCEPT_REQUIRED")
            return None
        envelope = {"jsonrpc": "2.0", "id": None}
        try:
            raw = self.rfile.read(size)
            if len(raw) != size:
                raise ValueError("incomplete body")
            value = parse(raw)
        except (ValueError, RecursionError, TimeoutError):
            self.rpc_error(envelope, -32700, "Malformed JSON", 400)
            return None
        request_id = value.get("id") if isinstance(value, dict) else None
        valid_id = (type(request_id) is int and abs(request_id) <= 2**53 - 1
                    or isinstance(request_id, str) and len(request_id.encode()) <= 128)
        if (not isinstance(value, dict) or value.get("jsonrpc") != "2.0"
                or value.keys() - {"jsonrpc", "id", "method", "params"}
                or not isinstance(value.get("method"), str)
                or ("id" in value and not valid_id)
                or not isinstance(value.get("params", {}), dict)):
            self.rpc_error(envelope, -32600, "Invalid JSON-RPC request", 400)
            return None
        return value

    def initialize(self, envelope, params, bearer):
        client = params.get("clientInfo")
        if (self.headers.get_all("Mcp-Session-Id")
                or not parameters(params, {"protocolVersion", "capabilities", "clientInfo"})
                or not isinstance(params.get("protocolVersion"), str)
                or not isinstance(params.get("capabilities"), dict)
                or not isinstance(client, dict)
                or any(not isinstance(client.get(key), str) or not client[key] for key in ("name", "version"))):
            return self.rpc_error(envelope, -32602, "Invalid initialization parameters")
        now = time.monotonic()
        sessions = self.server.sessions
        for key in [key for key, session in sessions.items() if session.expires <= now]:
            del sessions[key]
        if len(sessions) >= SESSION_LIMIT:
            return self.http_error(503, "MCP_SESSION_CAPACITY")
        key = secrets.token_urlsafe(24)
        sessions[key] = Session(hashlib.sha256(bearer.encode()).digest(), now + SESSION_TTL)
        self.reply(200, envelope | {"result": {
            "protocolVersion": PROTOCOL,
            "serverInfo": {"name": "ielts-retrieval", "version": INTERFACE},
            "capabilities": {"tools": {}},
        }}, session_id=key)

    def call(self, envelope, params, bearer, session):
        name = params.get("name")
        if not parameters(params, {"name", "arguments"}) or not isinstance(name, str):
            return self.rpc_error(envelope, -32602, "Invalid tool parameters")
        if name not in ARGUMENTS:
            return self.rpc_error(envelope, -32602, "Unknown or unsupported tool")
        if not session.allow_call():
            return self.reply(200, failure(envelope, "RATE_LIMITED"))
        try:
            args = request_for(name, params.get("arguments", {}))
        except (ValueError, ValidationError, RecursionError):
            return self.rpc_error(envelope, -32602, "Invalid tool arguments")
        try:
            if args is None:
                data = {"status": "ok"}
            else:
                payload = {"request": args}
                if len(wire(payload)) > INNER_LIMIT + len(b'{"request":}'):
                    return self.reply(200, failure(envelope, "REQUEST_SIZE_LIMIT"))
                data = rpc("retrieve_v1", payload, bearer, UPSTREAM_LIMIT)
                if len(wire(data)) > STRUCTURED_LIMIT:
                    return self.reply(200, failure(envelope, "RESPONSE_SIZE_LIMIT"))
                validate_result(args, data)
            reply = result(envelope, data, data["status"] == "REJECTED")
        except UpstreamFailure as error:
            reply = failure(envelope, str(error))
        except (ValueError, ValidationError, RecursionError):
            reply = failure(envelope, "INVALID_UPSTREAM_RESPONSE")
        return self.reply(200, reply)

    def do_POST(self):
        if not self.route() or (message := self.message()) is None or not (bearer := self.bearer()):
            return
        method = message["method"]
        params = message.get("params", {})
        envelope = {"jsonrpc": "2.0", "id": message.get("id")}
        if method == "initialize" and "id" in message:
            return self.initialize(envelope, params, bearer)
        _, session = self.session(bearer)
        if session is None:
            return
        if "id" not in message:
            if method == "notifications/initialized" and not session.initialized and parameters(params, set()):
                session.initialized = True
                return self.reply(202)
            if (method == "notifications/cancelled" and session.initialized
                    and parameters(params, {"requestId", "reason"})
                    and type(params.get("requestId")) in (str, int)
                    and isinstance(params.get("reason", ""), str)):
                return self.reply(202)
            return self.http_error(400, "UNSUPPORTED_NOTIFICATION")
        if method == "ping":
            if not parameters(params, set()):
                return self.rpc_error(envelope, -32602, "Invalid ping parameters")
            return self.reply(200, envelope | {"result": {}})
        if not session.initialized:
            return self.rpc_error(envelope, -32000, "MCP initialization incomplete")
        if method == "tools/list":
            if not parameters(params, set()):
                return self.rpc_error(envelope, -32602, "Invalid discovery parameters")
            return self.reply(200, envelope | {"result": {"tools": TOOLS}})
        if method == "tools/call":
            return self.call(envelope, params, bearer, session)
        return self.rpc_error(envelope, -32601, "Method not found")


class Server(HTTPServer):
    # shortcut: serial loopback lab transport, use a hardened HTTP server before any remote deployment.
    def __init__(self, port):
        super().__init__(("127.0.0.1", port), Gateway)
        self.sessions = {}


if __name__ == "__main__":
    with Server(int(os.environ["P06_PORT"])) as server:
        server.serve_forever()
