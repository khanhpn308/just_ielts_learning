"""Loopback P02 lab MCP server. Client credentials are Supabase Auth access tokens."""

import base64
import binascii
import json
import os
import re
import time
import urllib.error
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer

AUTH_URL = os.environ["P02_AUTH_URL"]
REST_URL = os.environ["P02_REST_URL"]
ISSUER = os.environ["P02_ISSUER"]
BODY_LIMIT = 2048
EMPTY = {"type": "object", "properties": {}, "additionalProperties": False}
TOOLS = [
    {"name": "health_check", "description": "Check the authenticated P02 lab connection.", "inputSchema": EMPTY},
    {"name": "get_my_profile", "description": "Read your synthetic lab profile.", "inputSchema": EMPTY},
    {
        "name": "get_event_receipt",
        "description": "Find one receipt in your own synthetic lab records.",
        "inputSchema": {
            "type": "object",
            "properties": {"event_id": {"type": "string", "format": "uuid"}},
            "required": ["event_id"],
            "additionalProperties": False,
        },
    },
]
for tool in TOOLS:
    tool["annotations"] = {"readOnlyHint": True, "openWorldHint": False}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        return None

UPSTREAM = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON member")
    return obj


def upstream_json(url, bearer, params=None):
    headers = {"Authorization": bearer}
    body = None
    if params is not None:
        headers |= {"Content-Type": "application/json", "Content-Profile": "ielts_p02_api"}
        body = json.dumps(params).encode()
    request = urllib.request.Request(url, data=body, headers=headers)
    with UPSTREAM.open(request, timeout=3) as response:
        raw = response.read(16385)
        if len(raw) > 16384:
            raise ValueError("upstream response too large")
        return json.loads(raw)


def authenticate(header):
    # Unverified claims are only used to reject early. GoTrue must verify the original token.
    if not re.fullmatch(r"Bearer [A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", header):
        return False
    try:
        encoded = header.split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)),
                            object_pairs_hook=unique_keys)
        if not isinstance(claims, dict):
            return False
        subject = str(uuid.UUID(claims["sub"]))
        expiry = claims["exp"]
        if (claims.get("iss") != ISSUER or claims.get("aud") != "authenticated"
                or claims.get("role") != "authenticated" or claims.get("is_anonymous") is not False
                or type(expiry) is not int or expiry <= time.time()):
            return False
    except (ValueError, KeyError, TypeError, AttributeError, binascii.Error, RecursionError):
        return False
    try:
        user = upstream_json(AUTH_URL + "/user", header)
    except urllib.error.HTTPError as error:
        if error.code in (401, 403):
            return False
        raise
    return user.get("id") == subject and user.get("is_anonymous") is False


def call_tool(name, args, bearer):
    if name in ("health_check", "get_my_profile") and args == {}:
        if name == "health_check":
            return {"status": "ok"}
        return upstream_json(REST_URL + "/rpc/get_my_profile", bearer, {})
    if name == "get_event_receipt" and isinstance(args, dict) and args.keys() == {"event_id"}:
        value = args["event_id"]
        try:
            if isinstance(value, str) and str(uuid.UUID(value)) == value:
                return upstream_json(REST_URL + "/rpc/get_event_receipt", bearer, {"requested_event_id": value})
        except ValueError:
            pass
    raise ValueError("unknown tool or invalid arguments")


class Gateway(BaseHTTPRequestHandler):
    allowed_origin = "http://127.0.0.1:55422"
    auth_challenge = "Bearer"

    def authorize(self, bearer):
        return None if authenticate(bearer) else 401

    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, *_args):
        # Request paths, headers, and bodies may contain secrets.
        pass

    def reply(self, status, data=None):
        body = json.dumps(data, allow_nan=False).encode() if data is not None else b""
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        if status == 401:
            self.send_header("WWW-Authenticate", self.auth_challenge)
        self.end_headers()
        self.wfile.write(body)

    def error(self, status, message):
        self.reply(status, {"error": message})

    def do_GET(self):
        self.error(405, "method not allowed")

    do_PUT = do_PATCH = do_DELETE = do_GET

    def do_POST(self):
        if self.path != "/mcp":
            return self.error(404, "route not found")
        if self.headers.get("Origin") not in (None, self.allowed_origin):
            return self.error(403, "origin denied")
        if self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length", [])) != 1:
            return self.error(400, "one content length required")
        length = self.headers["Content-Length"]
        if not re.fullmatch(r"[0-9]{1,9}", length):
            return self.error(400, "invalid content length")
        if int(length) > BODY_LIMIT:
            return self.error(413, "request too large")
        if self.headers.get_content_type() != "application/json":
            return self.error(415, "expected JSON")
        bearer = self.headers.get("Authorization", "")
        try:
            status = 401 if len(bearer) > 4096 else self.authorize(bearer)
            if status is not None:
                return self.error(status, "authentication required" if status == 401 else "permission denied")
        except (OSError, ValueError, AttributeError):
            return self.error(502, "authentication unavailable")
        try:
            message = json.loads(self.rfile.read(int(length)).decode(), object_pairs_hook=unique_keys)
        except (ValueError, RecursionError, TimeoutError):
            return self.error(400, "invalid JSON")
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
            return self.error(400, "invalid MCP request")
        method = message.get("method")
        if method == "notifications/initialized" and "id" not in message:
            return self.reply(202)
        request_id = message.get("id")
        params = message.get("params", {})
        if type(request_id) not in (int, str) or not isinstance(params, dict):
            return self.error(400, "invalid MCP request")
        envelope = {"jsonrpc": "2.0", "id": request_id}
        if method == "initialize":
            requested = params.get("protocolVersion")
            supported = ("2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25")
            result = {"protocolVersion": requested if requested in supported else supported[-1],
                      "serverInfo": {"name": "ielts-p02", "version": "0.1.0"}, "capabilities": {"tools": {}}}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            try:
                if params.keys() - {"name", "arguments", "_meta"}:
                    raise ValueError("invalid parameters")
                data = call_tool(params.get("name"), params.get("arguments", {}), bearer)
                result = {"content": [{"type": "text", "text": json.dumps(data)}]}
            except ValueError:
                return self.reply(200, envelope | {"error": {"code": -32602, "message": "invalid tool or arguments"}})
            except OSError:
                return self.error(502, "database unavailable")
        else:
            return self.reply(200, envelope | {"error": {"code": -32601, "message": "method not found"}})
        self.reply(200, envelope | {"result": result})


if __name__ == "__main__":
    # shortcut: loopback-only serial lab server, replace with a hardened TLS/rate-limited server before remote use.
    HTTPServer(("0.0.0.0", 8080), Gateway).serve_forever()
