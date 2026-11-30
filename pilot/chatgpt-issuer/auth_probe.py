#!/usr/bin/env python3
"""Operator-only hosted pilot identity probe; no learner RPCs or durable token storage."""
import argparse
import base64
import getpass
import json
import re
import sys
import urllib.error
import urllib.request
import uuid


class Reject(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", required=True)
    parser.add_argument("--expected-user", required=True, type=uuid.UUID)
    opts = parser.parse_args()
    if not re.fullmatch(r"https://[a-z0-9]{20}\.supabase\.co", opts.origin):
        raise Reject("INVALID_PROJECT_ORIGIN")
    print("Only use the isolated pilot project and synthetic Auth account.")
    if input("Type PILOT to continue: ") != "PILOT":
        raise Reject("OPERATOR_CANCELLED")
    email = input("Synthetic account email: ").strip()
    key = getpass.getpass("Supabase publishable key (sb_publishable_...): ")
    if not key.startswith("sb_publishable_") or any(c.isspace() for c in key):
        raise Reject("PUBLISHABLE_KEY_REQUIRED")
    password = getpass.getpass("Synthetic Supabase Auth password: ")
    if not email or not password:
        raise Reject("MISSING_CREDENTIAL")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def request(path, method, data=None, token=None):
        headers = {"apikey": key, "Accept": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        body = None if data is None else json.dumps(data).encode()
        if body is not None:
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(opts.origin + path, data=body, headers=headers, method=method)
        try:
            with opener.open(req, timeout=15) as res:
                raw = res.read(131073)
                if len(raw) > 131072:
                    raise Reject("RESPONSE_LIMIT")
                return res.status, json.loads(raw) if raw else None
        except urllib.error.HTTPError as exc:
            # Never print Auth error bodies or request URLs.
            return exc.code, None

    token = None
    try:
        status, session = request("/auth/v1/token?grant_type=password", "POST",
                                  {"email": email, "password": password})
        if status != 200 or not isinstance(session, dict):
            raise Reject("PASSWORD_SIGN_IN_FAILED_" + str(status))
        token = session.get("access_token")
        if not isinstance(token, str) or len(token) > 8192:
            raise Reject("MISSING_ACCESS_TOKEN")
        # Authoritative online token validation by Supabase Auth, not a local decode.
        status, user = request("/auth/v1/user", "GET", token=token)
        if status != 200 or not isinstance(user, dict) or user.get("id") != str(opts.expected_user):
            raise Reject("OWNER_MISMATCH_OR_TOKEN_REJECTED")
        # The server-validated JWT payload is inspected only for required contract fields.
        payload = token.split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if (claims.get("iss") != opts.origin + "/auth/v1"
                or claims.get("sub") != str(opts.expected_user)
                or claims.get("aud") != "authenticated"
                or claims.get("role") != "authenticated"
                or claims.get("is_anonymous") is not False
                or "client_id" in claims):
            raise Reject("SESSION_CONTRACT_MISMATCH")
        uuid.UUID(claims["session_id"])
        print("PASS genuine Supabase password session and exact pilot identity")
    finally:
        if token:
            status, _ = request("/auth/v1/logout?scope=local", "POST", token=token)
            if status not in (200, 204):
                raise Reject("LOCAL_LOGOUT_UNCONFIRMED_" + str(status))
            print("PASS local logout accepted (not a live-session revocation proof)")
    print("RESULT HOSTED_IDENTITY_PROBE_PASS")


if __name__ == "__main__":
    try:
        main()
    except Reject as exc:
        print("FAIL", exc, file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        print("FAIL", type(exc).__name__, file=sys.stderr)
        sys.exit(1)
