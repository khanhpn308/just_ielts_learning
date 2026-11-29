"""Run bounded probes against the synthetic loopback pilot and print fixed results."""

import base64
import hashlib
import json
from pathlib import Path
import secrets
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


AUTH = "http://127.0.0.1:55421"
GATEWAY = "http://127.0.0.1:55422"
AS_METADATA = AUTH + "/.well-known/oauth-authorization-server"
RESOURCE = "https://ielts-resource.example.invalid/mcp"
CALLBACK = "http://127.0.0.1:55424/callback"
READ_SCOPE = "learner-state:read"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        return None


HTTP = build_opener(ProxyHandler({}), NoRedirect())


def request(url, method="GET", payload=None, bearer=None, form=False, extra_headers=None):
    headers = dict(extra_headers or {})
    body = None
    if payload is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded" if form else "application/json"
        body = (urlencode(payload) if form else json.dumps(payload)).encode()
    if bearer:
        headers["Authorization"] = "Bearer " + bearer
    req = Request(url, method=method, data=body, headers=headers)
    try:
        response = HTTP.open(req, timeout=5)
    except HTTPError as error:
        response = error
    with response:
        if response.headers.get_content_type() == "application/json":
            data = response.read(65537)
            if len(data) > 65536:
                raise ValueError("probe response too large")
            payload = json.loads(data) if data else {}
        else:
            payload = {}
        return response.status, response.headers, payload


def check(label, success):
    if not success:
        raise SystemExit("FAIL " + label)
    print("PASS " + label, flush=True)


def claims(token):
    encoded = token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)))


def mcp(method, token=None, params=None, headers=None):
    headers = {"Accept": "application/json, text/event-stream"} | (headers or {})
    return request(GATEWAY + "/mcp", "POST", {
        "jsonrpc": "2.0", "id": 1, "method": method, "params": params or {},
    }, bearer=token, extra_headers=headers)


def ready():
    for _ in range(30):
        try:
            status, _, auth = request(AUTH + "/health")
            probe, headers, _ = mcp("initialize")
            if status == 200 and str(auth.get("version", "")).startswith("v2.199.0") and probe == 401:
                check("GoTrue responds and MCP endpoint challenges unauthenticated initialize",
                      headers["WWW-Authenticate"] == "Bearer")
                return
        except (OSError, ValueError):
            pass
        time.sleep(1)
    raise SystemExit("FAIL GoTrue health or MCP transport did not become ready")


def login_a(config):
    status, _, login = request(AUTH + "/token?grant_type=password", "POST", {
        "email": "p02-a@example.invalid", "password": config["P02_LEARNER_A_PASSWORD"],
    })
    check("local password-grant login", status == 200)
    return login


def read_config(env_file):
    return dict(line.split("=", 1) for line in env_file.read_text().splitlines())


def diagnose(env_file):
    config = read_config(env_file)
    sensitive = list(config.values())

    for path in ("/.well-known/oauth-protected-resource/mcp", "/.well-known/oauth-protected-resource"):
        check("P02 gateway metadata GET returns 405 at " + path, request(GATEWAY + path)[0] == 405)
    check("P02 challenge has no resource_metadata", mcp("initialize")[1]["WWW-Authenticate"] == "Bearer")

    status, _, metadata = request(AS_METADATA)
    check("pinned GoTrue exposes local OAuth server metadata", status == 200 and
          metadata["issuer"] == AUTH and metadata["authorization_endpoint"] == AUTH + "/oauth/authorize" and
          metadata["token_endpoint"] == AUTH + "/oauth/token" and
          {"authorization_code", "refresh_token"} <= set(metadata["grant_types_supported"]) and
          "S256" in metadata["code_challenge_methods_supported"])
    check("GoTrue advertises no application read scope", READ_SCOPE not in metadata["scopes_supported"])
    check("pinned GoTrue also advertises plain PKCE", "plain" in metadata["code_challenge_methods_supported"])
    check("symmetric lab signer has no public JWKS key",
          request(AUTH + "/.well-known/jwks.json")[2].get("keys") == [])

    registration = {"client_name": "IELTS synthetic local OAuth diagnostic",
                    "redirect_uris": [CALLBACK], "token_endpoint_auth_method": "none",
                    "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"]}
    check("local DCR metadata points to the pinned GoTrue route",
          metadata.get("registration_endpoint") == AUTH + "/oauth/clients/register")
    status, _, client = request(AUTH + "/oauth/clients/register", "POST", registration)
    check("loopback public test client registration", status == 201)
    client_id = client["client_id"]
    sensitive.append(client_id)

    login = login_a(config)
    password_token = login["access_token"]
    sensitive.extend([password_token, login["refresh_token"], claims(password_token)["sub"],
                      "p02-a@example.invalid", "p02-b@example.invalid"])
    status, _, initialize = mcp("initialize", password_token, {"protocolVersion": "2025-11-25"})
    check("local MCP initializes 2025-11-25", status == 200 and
          initialize["result"]["protocolVersion"] == "2025-11-25")
    status, _, initialize = mcp("initialize", password_token, {"protocolVersion": "1900-01-01"})
    check("local MCP offers latest supported version on unknown version", status == 200 and
          initialize["result"]["protocolVersion"] == "2025-11-25")
    status, _, tools = mcp("tools/list", password_token)
    check("local MCP discovers exactly three read tools", status == 200 and
          {tool["name"] for tool in tools["result"]["tools"]} ==
          {"health_check", "get_my_profile", "get_event_receipt"})
    check("untrusted browser origin rejected",
          mcp("tools/list", password_token, headers={"Origin": "https://other.example.invalid"})[0] == 403)

    verifier = secrets.token_urlsafe(48)
    state = secrets.token_urlsafe(24)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    params = {"client_id": client_id, "redirect_uri": CALLBACK, "response_type": "code",
              "resource": RESOURCE, "scope": "email", "state": state,
              "code_challenge_method": "S256", "code_challenge": challenge}

    def authorize(values):
        return request(AUTH + "/oauth/authorize?" + urlencode(values))

    def query(headers):
        return parse_qs(urlsplit(headers.get("Location", "")).query)

    status, headers, _ = authorize(params | {"redirect_uri": CALLBACK + "/wrong"})
    check("unregistered redirect denied without redirect", status == 400 and "Location" not in headers)
    _, headers, _ = authorize(params | {"scope": READ_SCOPE})
    check("application read scope rejected by stock GoTrue", "error" in query(headers))
    _, headers, _ = authorize(params | {"code_challenge": ""})
    check("missing PKCE challenge rejected", "error" in query(headers))
    _, headers, _ = authorize(params | {"resource": "relative-resource"})
    check("malformed resource indicator rejected", "error" in query(headers))
    status, headers, _ = authorize(params)
    location = urlsplit(headers.get("Location", ""))
    check("S256 authorization reaches configured consent path",
          status in (302, 303) and location.scheme + "://" + location.netloc == GATEWAY and
          location.path == "/oauth/consent")
    authorization_id = query(headers)["authorization_id"][0]
    sensitive.append(authorization_id)
    authorization = AUTH + "/oauth/authorizations/" + authorization_id
    status, _, details = request(authorization, bearer=password_token)
    check("authorization details bind the pending consent to the signed-in user",
          status == 200 and details.get("scope") == "email")
    consent = authorization + "/consent"
    status, _, response = request(consent, "POST", {"action": "approve"}, password_token)
    redirect = urlsplit(response.get("redirect_url", ""))
    callback = parse_qs(redirect.query)
    check("genuine consent approval and callback state match",
          status == 200 and redirect._replace(query="").geturl() == CALLBACK and
          callback["state"] == [state] and bool(callback.get("code")))

    code_params = {"grant_type": "authorization_code", "client_id": client_id, "redirect_uri": CALLBACK,
                   "resource": RESOURCE, "code": callback["code"][0], "code_verifier": verifier}

    def exchange(data):
        return request(AUTH + "/oauth/token", "POST", data, form=True)

    for label, invalid in (
        ("incorrect OAuth client", {"client_id": "00000000-0000-4000-8000-000000000000"}),
        ("incorrect exchange redirect URI", {"redirect_uri": CALLBACK + "/wrong"}),
        ("invalid PKCE verifier", {"code_verifier": "x" * 64}),
        ("missing PKCE verifier", {"code_verifier": ""}),
    ):
        check(label + " rejected", exchange(code_params | invalid)[0] in (400, 401))

    wrong_resource = code_params | {"resource": "https://other.example.invalid/mcp"}
    check("GoTrue rejects a mismatched resource in JSON",
          request(AUTH + "/oauth/token", "POST", wrong_resource)[0] == 400)
    status, _, oauth = exchange(code_params)
    check("normal form code exchange succeeds", status in (200, 201))
    token = oauth["access_token"]
    scope = claims(token).get("scope")
    sensitive.extend([callback["code"][0], state, verifier, token, oauth["refresh_token"]])
    check("OAuth authorization code replay rejected", exchange(code_params)[0] == 400)
    check("verified OAuth user matches password-grant user",
          request(AUTH + "/user", bearer=token)[2].get("id") == claims(password_token)["sub"])
    check("OAuth token identifies client and consented identity scope",
          claims(token).get("client_id") == client_id and scope == "email")
    check("GoTrue token remains generic-audience and lacks resource binding",
          claims(token).get("aud") == "authenticated" and "resource" not in claims(token))
    status, _, profile = mcp("tools/call", password_token, {"name": "get_my_profile"})
    check("P02 local bearer reads the authenticated learner profile",
          status == 200 and json.loads(profile["result"]["content"][0]["text"])["timezone"] == "Asia/Ho_Chi_Minh")

    refresh_params = {"grant_type": "refresh_token", "client_id": client_id,
                      "refresh_token": oauth["refresh_token"]}
    status, _, refreshed = exchange(refresh_params)
    check("OAuth refresh succeeds", status in (200, 201))
    new_token = refreshed["access_token"]
    sensitive.extend([new_token, refreshed["refresh_token"]])
    check("OAuth refresh preserves subject, session, client and scope", all(
        claims(new_token).get(key) == claims(token).get(key) for key in ("sub", "session_id", "client_id", "scope")
    ))
    status, _, _ = request(AUTH + "/user/oauth/grants?" + urlencode({"client_id": client_id}),
                           "DELETE", bearer=password_token)
    check("OAuth grant revocation succeeds", status in (200, 204))
    check("revoked OAuth refresh rejected", exchange(
        refresh_params | {"refresh_token": refreshed["refresh_token"]})[0] in (400, 401))
    check("revoked OAuth access denied before expiry",
          claims(new_token)["exp"] > time.time() and mcp("tools/list", new_token)[0] == 401)

    compose = ["docker", "--context", "default", "compose", "-p", "ielts-p02-1", "--env-file",
               str(env_file), "-f", "supabase/p02/compose.yaml", "-f", "supabase/p02-1/compose.yaml"]
    logs = subprocess.run(compose + ["logs", "--no-color"], capture_output=True, check=True, timeout=15).stdout
    check("pilot logs omit tested credential and private fixture canaries",
          all(value.encode() not in logs for value in sensitive + ["P02-PRIVATE-PAYLOAD-CANARY"]))


if __name__ == "__main__":
    try:
        if sys.argv[2] == "ready":
            ready()
        elif sys.argv[2] == "outage":
            token = login_a(read_config(Path(sys.argv[1])))["access_token"]
            status, _, body = mcp("tools/call", token, {"name": "get_my_profile"})
            check("unavailable internal Data API fails closed", status == 502 and
                  body == {"error": "database unavailable"})
        else:
            diagnose(Path(sys.argv[1]))
    except (OSError, ValueError, KeyError, IndexError, TypeError, subprocess.SubprocessError) as error:
        raise SystemExit("Probe stopped before completing: " + type(error).__name__) from None
