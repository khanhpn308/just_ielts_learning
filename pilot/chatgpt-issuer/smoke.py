#!/usr/bin/env python3
"""Actual local OAuth HTTP round trip; only fixed outcome labels, never tokens."""
import base64
import hashlib
import http.cookiejar
import json
import os
import re
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request
from getpass import getpass

BASE = os.environ.get("IELTS_PILOT_HTTPS_ORIGIN", "http://127.0.0.1:8766")
HTTPS = BASE != "http://127.0.0.1:8766"
if HTTPS and not re.fullmatch(r"https://[a-z0-9-]+\.trycloudflare\.com", BASE):
    sys.exit("FAIL invalid_https_origin")
RESOURCE = BASE + "/pilot-resource"
CLIENT = "ielts-local-pilot"
CALLBACK = "http://127.0.0.1:8765/callback"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def client():
    return urllib.request.build_opener(urllib.request.ProxyHandler({}),
        NoRedirect(), urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def request(opener, url, data=None, token=None, origin=False):
    headers = {"Accept": "application/json, text/html"}
    if token:
        headers["Authorization"] = "Bearer " + token
    if origin:
        headers["Origin"] = BASE
    if data is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
        data = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        response = opener.open(req, timeout=10)
    except urllib.error.HTTPError as exc:
        response = exc
    with response:
        if response.code == 200 and "/interaction/" in url and data is None:
            require(response.headers.get("Referrer-Policy") == "same-origin", "interaction form referrer policy")
        if HTTPS:
            for cookie in response.headers.get_all("Set-Cookie", []):
                attributes = {part.strip().lower() for part in cookie.split(";")[1:]}
                if not {"secure", "httponly"} <= attributes:
                    raise RuntimeError("insecure_cookie")
        return response.code, response.headers.get("Location"), response.read(65537).decode("utf-8", "replace")


def require(condition, name):
    if not condition:
        raise RuntimeError(name)
    print("PASS " + name, flush=True)


def params(method="S256", resource=RESOURCE):
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    p = dict(client_id=CLIENT, redirect_uri=CALLBACK, response_type="code",
             scope="openid offline_access learner:read", prompt="consent",
             state=secrets.token_urlsafe(24), code_challenge=challenge if method == "S256" else verifier,
             code_challenge_method=method)
    if resource is not None:
        p["resource"] = resource
    return p, verifier


def local_location(location):
    url = urllib.parse.urljoin(BASE, location or "")
    if urllib.parse.urlsplit(url)[:2] != urllib.parse.urlsplit(BASE)[:2]:
        raise RuntimeError("unexpected_redirect")
    return url


def start(opener, p):
    return request(opener, BASE + "/auth?" + urllib.parse.urlencode(p))


def authorize(password, approve=True):
    opener = client()
    p, verifier = params()
    status, location, _ = start(opener, p)
    require(status in (302,303) and "/interaction/" in (location or ""), "S256 exact resource starts interaction")
    for _ in range(12):
        if location and location.startswith(CALLBACK + "?"):
            q = urllib.parse.parse_qs(urllib.parse.urlsplit(location).query)
            require(q.get("state") == [p["state"]], "callback state exact")
            if not approve:
                require(q.get("error") == ["access_denied"] and "code" not in q, "decline has no code")
                return None
            require(bool(q.get("code")) and "error" not in q, "authorization code returned")
            return opener, q["code"][0], verifier
        url = local_location(location)
        status, location, body = request(opener, url)
        if status in (302,303):
            continue
        require(status == 200 and "/interaction/" in url, "local interaction page")
        match = re.search(r'<form method="post" action="([^"]+)">.*?name="csrf" value="([a-f0-9]{64})"', body, re.S)
        if not match:
            raise RuntimeError("missing_form")
        action = local_location(match[1])
        data = {"csrf": match[2]}
        if action.endswith("/login"):
            data["password"] = password
        elif action.endswith("/consent"):
            data["decision"] = "approve" if approve else "deny"
        else:
            raise RuntimeError("unexpected_form")
        status, location, _ = request(opener, action, data, origin=True)
        require(status in (302,303), "interaction submitted")
    raise RuntimeError("too_many_redirects")


def exchange(opener, code, verifier, resource):
    return request(opener, BASE + "/token", dict(grant_type="authorization_code",
        client_id=CLIENT, redirect_uri=CALLBACK, code=code, code_verifier=verifier, resource=resource))


def main():
    password = getpass("Synthetic pilot password (not displayed): ")
    opener = client()
    status, _, body = request(opener, BASE + "/.well-known/openid-configuration")
    meta = json.loads(body)
    require(status == 200 and meta["issuer"] == BASE and meta["code_challenge_methods_supported"] == ["S256"], "discovery S256 only")
    for label, method, resource in [("plain PKCE denied","plain",RESOURCE), ("missing resource denied","S256",None), ("foreign resource denied","S256","https://example.invalid/mcp"), ("malformed resource denied","S256","bad-resource")]:
        p, _ = params(method,resource)
        status, _, body = start(opener,p)
        require(status == 400 and "error" in json.loads(body),label)
    require(request(opener, RESOURCE)[0] == 401,"missing bearer denied")
    authorize(password, approve=False)
    a, code, verifier = authorize(password)
    status, _, body = exchange(a,code,verifier,"https://example.invalid/mcp")
    require(status == 400 and "access_token" not in json.loads(body), "foreign token resource denied")
    a, code, verifier = authorize(password)
    status, _, body = exchange(a,code,verifier,RESOURCE)
    tokens = json.loads(body)
    require(status == 200 and bool(tokens.get("access_token")) and bool(tokens.get("refresh_token")), "scoped token and refresh issued")
    token = tokens["access_token"]
    require(request(a,RESOURCE,token=token)[0] == 200,"own scoped synthetic read")
    status, _, body = request(a,BASE+"/token",dict(grant_type="refresh_token",client_id=CLIENT,refresh_token=tokens["refresh_token"],resource="https://example.invalid/mcp"))
    require(status == 400 and "access_token" not in json.loads(body),"refresh cannot expand resource")
    status, _, _ = request(a,BASE+"/token/revocation",dict(client_id=CLIENT,token=token,token_type_hint="access_token"))
    require(status == 200 and request(a,RESOURCE,token=token)[0] == 401,"revoked access token denied")
    if HTTPS:
        print("PASS HTTPS round trip with secure HttpOnly cookies")
    print("RESULT " + ("HTTPS_SYNTHETIC_ISSUER_PASS" if HTTPS else "LOCAL_SYNTHETIC_ISSUER_PASS"))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # Do not emit token, password, URL parameters or response body.
        print("FAIL", str(exc) if isinstance(exc,RuntimeError) else type(exc).__name__, file=sys.stderr)
        sys.exit(1)
