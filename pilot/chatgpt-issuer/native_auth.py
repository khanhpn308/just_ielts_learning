"""R04 isolated native identity adapter. No MCP entry point and no write API.

Supabase Auth validates the genuine bearer online. P05 additionally checks
the database's live session predicate; a JWT decode alone never authorizes.
Only the isolated synthetic pilot is supported. Do not use real credentials.
"""
import base64
import getpass
import hmac
import json
import re
import sys
import time
import urllib.error
import urllib.request
from uuid import UUID

ORIGIN = "https://lltwknjrtxqmsosmjuwv.supabase.co"
OWNER = "6855d7d4-12b0-49db-a09c-f3f6b35a2d3d"
EMAIL = "pilot-learner@example.com"
VERSION = "selective-retrieval-v1"
MAX_RESPONSE = 131072


class Denied(ValueError):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def uuid_exact(value):
    if not isinstance(value, str) or str(UUID(value)) != value:
        raise Denied("SESSION_CONTRACT")
    return value


def claims_for(bearer, now):
    if (not isinstance(bearer, str) or len(bearer) > 8192
            or not re.fullmatch(r"[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", bearer)):
        raise Denied("TOKEN_FORMAT")
    try:
        part = bearer.split(".")[1]
        doc = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
        if (not isinstance(doc, dict) or doc.get("iss") != ORIGIN + "/auth/v1"
                or doc.get("sub") != OWNER or doc.get("aud") != "authenticated"
                or doc.get("role") != "authenticated" or doc.get("is_anonymous") is not False
                or "client_id" in doc or type(doc.get("exp")) is not int
                or doc["exp"] <= now):
            raise Denied("SESSION_CONTRACT")
        return OWNER, uuid_exact(doc.get("session_id")), doc["exp"]
    except (TypeError, ValueError, KeyError, UnicodeError):
        raise Denied("SESSION_CONTRACT") from None


class HostedNativeSession:
    """Private native process owns one fixed bearer; no refresh or model access."""

    def __init__(self, key, *, transport=None, clock=time.time):
        if not isinstance(key, str) or not re.fullmatch(r"sb_publishable_[A-Za-z0-9_-]+", key):
            raise Denied("PUBLISHABLE_KEY_REQUIRED")
        self._key = key
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        self._transport = transport or self._http
        self._clock = clock
        self._token = None
        self._binding = None
        self._closed = False

    def _http(self, path, method, body, bearer, schema):
        headers = {"apikey": self._key, "Accept": "application/json"}
        if bearer is not None:
            headers["Authorization"] = "Bearer " + bearer
        if body is not None:
            headers["Content-Type"] = "application/json"
        if schema is not None:
            headers["Content-Profile"] = schema
        request = urllib.request.Request(ORIGIN + path, method=method, headers=headers,
                                        data=None if body is None else json.dumps(body).encode())
        try:
            with self._opener.open(request, timeout=12) as response:
                raw = response.read(MAX_RESPONSE + 1)
                if len(raw) > MAX_RESPONSE:
                    raise Denied("RESPONSE_LIMIT")
                return response.status, json.loads(raw) if raw else None
        except urllib.error.HTTPError as exc:
            # Do not return error bodies, tokens, headers or URLs.
            code = exc.code
            exc.close()
            return code, None
        except (OSError, ValueError, UnicodeError):
            raise Denied("AUTH_OR_API_UNAVAILABLE") from None

    def open(self, password):
        if self._closed or self._token is not None or not isinstance(password, str) or not password:
            raise Denied("LOGIN_DENIED")
        status, doc = self._transport("/auth/v1/token?grant_type=password", "POST",
                                      {"email": EMAIL, "password": password}, None, None)
        token = doc.get("access_token") if isinstance(doc, dict) else None
        if status != 200 or not isinstance(token, str) or len(token) > 8192:
            raise Denied("LOGIN_DENIED")
        self._token = token
        try:
            self._binding = self.verify(token)
            return self._binding
        except Exception:
            self.close()
            raise

    def verify(self, bearer):
        if (self._closed or self._token is None or not isinstance(bearer, str)
                or len(bearer) > 8192 or not hmac.compare_digest(bearer.encode(), self._token.encode())):
            raise Denied("TOKEN_NOT_BOUND")
        bound = claims_for(bearer, self._clock())
        status, user = self._transport("/auth/v1/user", "GET", None, bearer, None)
        if status != 200 or not isinstance(user, dict) or user.get("id") != OWNER:
            raise Denied("ONLINE_IDENTITY_DENIED")
        if claims_for(bearer, self._clock()) != bound or (self._binding is not None and self._binding != bound):
            raise Denied("SESSION_CHANGED")
        return bound

    def _retrieve(self, request):
        # Private transport: caller must validate the exact P05 request contract.
        token = self._token
        self.verify(token)
        status, doc = self._transport("/rest/v1/rpc/retrieve_v1", "POST",
                                      {"request": request}, token, "ielts_p05_api")
        self.verify(token)
        if status != 200 or not isinstance(doc, dict):
            raise Denied("PROFILE_READ_REJECTED")
        return doc

    def _profile_request(self, token):
        return self._transport("/rest/v1/rpc/retrieve_v1", "POST",
                               {"request": {"version": VERSION, "operation": "get_my_profile", "filters": {}}},
                               token, "ielts_p05_api")

    def profile(self):
        self.verify(self._token)
        status, doc = self._profile_request(self._token)
        if (status != 200 or not isinstance(doc, dict) or doc.get("status") != "OK"
                or doc.get("version") != VERSION or doc.get("operation") != "get_my_profile"
                or type(doc.get("revision")) is not int or doc["revision"] < 0
                or doc.get("timezone") != "Asia/Ho_Chi_Minh"
                or not isinstance(doc.get("records"), list) or len(doc["records"]) != 1
                or not isinstance(doc["records"][0], dict)
                or doc["records"][0].get("revision") != doc["revision"]):
            raise Denied("PROFILE_READ_REJECTED")
        self.verify(self._token)
        return doc["revision"]

    def close(self, *, prove_revocation=False):
        if self._closed:
            return False
        self._closed = True
        token, self._token = self._token, None
        self._binding = None
        if token is None:
            return False
        status, _ = self._transport("/auth/v1/logout?scope=local", "POST", None, token, None)
        if status not in (200, 204):
            raise Denied("LOGOUT_UNCONFIRMED")
        if prove_revocation:
            # The original bearer is intentionally used once for the read-only
            # negative test. An expired token cannot prove session revocation.
            claims_for(token, self._clock())
            status, _ = self._profile_request(token)
            claims_for(token, self._clock())
            if status not in (401, 403):
                raise Denied("REVOKED_READ_NOT_PROVEN")
        return True


def main():
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        raise Denied("PRIVATE_TERMINAL_REQUIRED")
    if input("Isolated synthetic pilot only. Type PILOT: ") != "PILOT":
        raise Denied("CANCELLED")
    session = HostedNativeSession(getpass.getpass("Supabase publishable key: "))
    try:
        session.open(getpass.getpass("Synthetic Supabase Auth password: "))
        print("PASS online native identity and exact password session")
        revision = session.profile()
        print("PASS genuine JWT P05 profile, revision", revision)
        if not session.close(prove_revocation=True):
            raise Denied("LOGOUT_UNCONFIRMED")
        print("PASS original unexpired JWT denied by P05 after logout")
        print("RESULT R04_NATIVE_IDENTITY_PREFLIGHT_PASS")
    finally:
        session.close()


if __name__ == "__main__":
    try:
        main()
    except (Exception, KeyboardInterrupt) as exc:
        # Only fixed internal codes; never print arbitrary exception text.
        print("FAIL", str(exc) if type(exc) is Denied else type(exc).__name__, file=sys.stderr)
        sys.exit(1)
