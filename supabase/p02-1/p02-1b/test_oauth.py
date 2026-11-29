"""Exercise real GoTrue, MCP and PostgREST with synthetic loopback installations."""

import base64
import hashlib
import json
import secrets
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from diagnose import CALLBACK, READ_SCOPE, check, claims, read_config, request

OWN = "00000000-0000-4000-8000-000000000001"
OTHER = "00000000-0000-4000-8000-000000000002"
OAUTH = {"client_name": "Synthetic MCP test",
         "redirect_uris": [CALLBACK], "token_endpoint_auth_method": "none",
         "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"]}


def redirect_query(headers):
    return parse_qs(urlsplit(headers.get("Location", "")).query)


class Lab:
    def __init__(self, directory, lab_id, slot):
        config_path = directory / f"{slot}.env"
        self.config = read_config(config_path)
        self.auth = f"http://127.0.0.1:{self.config['LAB_AUTH_PORT']}"
        self.origin = f"http://127.0.0.1:{self.config['LAB_MCP_PORT']}"
        self.resource = self.origin + "/mcp"
        self.metadata = self.origin + "/.well-known/oauth-protected-resource/mcp"
        self.slot = slot
        self.canaries = [*self.config.values(), "P02-PRIVATE-PAYLOAD-CANARY",
                         "p02-a@example.invalid", "p02-b@example.invalid"]
        self.compose = ["docker", "--context", "default", "compose", "-p", f"ielts-p021b-{lab_id}-{slot}",
                        "--env-file", str(config_path), "-f", "supabase/p02/compose.yaml",
                        "-f", "supabase/p02-1/compose.yaml", "-f", str(Path(__file__).with_name("compose.yaml"))]

    def mcp(self, method, token=None, params=None):
        return request(self.resource, "POST", {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
                       token, extra_headers={"Accept": "application/json, text/event-stream"})

    def call(self, token, name, arguments=None):
        return self.mcp("tools/call", token, {"name": name, "arguments": arguments or {}})

    def rpc(self, token, name, args=None, schema="ielts_p02_api"):
        probe = """
import json
import sys
import urllib.error
import urllib.request
bearer, name, args, schema = json.load(sys.stdin)
req = urllib.request.Request('http://rest:3000/rpc/' + name, json.dumps(args).encode(),
    headers={'Authorization': 'Bearer ' + bearer, 'Content-Type': 'application/json', 'Content-Profile': schema})
try:
    response = urllib.request.urlopen(req, timeout=3)
except urllib.error.HTTPError as error:
    response = error
with response:
    code = json.load(response).get('code', '') if response.status >= 400 else ''
    print(response.status, code)
"""
        done = subprocess.run(self.compose + ["exec", "-T", "gateway", "python", "-c", probe],
                              input=json.dumps([token, name, args or {}, schema]), text=True,
                              capture_output=True, check=True, timeout=12)
        return int(done.stdout.split()[0])

    def login(self, slot):
        status, _, body = request(self.auth + "/token?grant_type=password", "POST",
                                  {"email": f"p02-{slot.lower()}@example.invalid",
                                   "password": self.config[f"P02_LEARNER_{slot}_PASSWORD"]})
        check(f"{self.slot} genuine synthetic {slot} login", status == 200)
        self.canaries.extend([body["access_token"], body["refresh_token"], claims(body["access_token"])["sub"]])
        return body["access_token"]

    def client(self, login, resource, permission=True):
        status, _, client = request(self.auth + "/oauth/clients/register", "POST", OAUTH)
        check(f"{self.slot} genuine public client registration", status == 201)
        client_id = client["client_id"]
        self.canaries.append(client_id)
        if permission is not None:
            sql = """
insert into ielts_p021b.client_grants values
(:'client'::uuid, :'learner'::uuid, :'resource', :'permission'::boolean);
"""
            subprocess.run(self.compose + ["exec", "-T", "db", "psql", "-h", "127.0.0.1", "-X",
                           "-U", "postgres", "-d", "postgres", "-v", "ON_ERROR_STOP=1",
                           "-v", "client=" + client_id, "-v", "learner=" + claims(login)["sub"],
                           "-v", "resource=" + resource, "-v", "permission=" + str(permission).lower()],
                           input=sql, text=True, capture_output=True, check=True, timeout=12)
        return client_id

    def exchange(self, values):
        return request(self.auth + "/oauth/token", "POST", values, form=True)

    def authorize(self, client_id, login, resource, negatives=False):
        verifier = secrets.token_urlsafe(48)
        state = secrets.token_urlsafe(24)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
        params = {"client_id": client_id, "redirect_uri": CALLBACK, "response_type": "code",
                  "resource": resource, "scope": "email", "state": state,
                  "code_challenge_method": "S256", "code_challenge": challenge}

        def authorize(values):
            return request(self.auth + "/oauth/authorize?" + urlencode(values))

        if negatives:
            status, headers, _ = authorize(params | {"redirect_uri": CALLBACK + "/unregistered"})
            check("unregistered callback denied without redirect", status == 400 and "Location" not in headers)
            for label, changes in (("relative resource", {"resource": "relative"}),
                                   ("missing PKCE challenge", {"code_challenge": ""}),
                                   ("application scope in stock GoTrue", {"scope": READ_SCOPE})):
                _, headers, _ = authorize(params | changes)
                check(label + " denied", "error" in redirect_query(headers))
        status, headers, _ = authorize(params)
        landing = urlsplit(headers.get("Location", ""))
        check(f"{self.slot} S256 request reaches configured consent route",
              status in (302, 303) and landing._replace(query="").geturl() == self.origin + "/oauth/consent")
        authorization_id = redirect_query(headers)["authorization_id"][0]
        consent = self.auth + "/oauth/authorizations/" + authorization_id
        check(f"{self.slot} consent details available to authenticated learner",
              request(consent, bearer=login)[0] == 200)
        status, _, approval = request(consent + "/consent", "POST", {"action": "approve"}, login)
        callback = urlsplit(approval.get("redirect_url", ""))
        response = parse_qs(callback.query)
        check(f"{self.slot} consent and callback state confirmed",
              status == 200 and callback._replace(query="").geturl() == CALLBACK and response.get("state") == [state])
        code = response["code"][0]
        self.canaries.extend([state, verifier, authorization_id, code])
        values = {"grant_type": "authorization_code", "client_id": client_id, "redirect_uri": CALLBACK,
                  "code": code, "code_verifier": verifier, "resource": resource}
        if negatives:
            for label, changes in (("invalid verifier", {"code_verifier": "x" * 64}),
                                   ("missing verifier", {"code_verifier": ""}),
                                   ("unregistered client", {"client_id": OWN})):
                check(label + " denied at token endpoint", self.exchange(values | changes)[0] in (400, 401))
        status, _, body = self.exchange(values)
        check(f"{self.slot} genuine form code exchange", status in (200, 201))
        check(f"{self.slot} sequential code reuse denied", self.exchange(values)[0] == 400)
        self.canaries.extend([body["access_token"], body["refresh_token"]])
        signed = claims(body["access_token"])
        check(f"{self.slot} stock audience, OAuth client, identity scope and subject",
              signed.get("aud") == "authenticated" and signed.get("client_id") == client_id
              and signed.get("scope") == "email" and signed.get("sub") == claims(login)["sub"]
              and "resource" not in signed)
        return body

    def discovery(self):
        for _ in range(30):
            try:
                if request(self.metadata)[0] == 200:
                    break
            except OSError:
                pass
            time.sleep(1)
        status, _, metadata = request(self.metadata)
        check(f"{self.slot} protected resource discovery matches canonical endpoint",
              status == 200 and metadata["resource"] == self.resource and metadata["authorization_servers"] == [self.auth])
        status, headers, _ = self.mcp("initialize")
        check(f"{self.slot} missing bearer yields exact discovery challenge",
              status == 401 and headers["WWW-Authenticate"] == f'Bearer resource_metadata="{self.metadata}"')
        status, _, metadata = request(self.auth + "/.well-known/oauth-authorization-server")
        check(f"{self.slot} stock authorization server discovery",
              status == 200 and metadata["issuer"] == self.auth
              and metadata["token_endpoint"] == self.auth + "/oauth/token"
              and "S256" in metadata["code_challenge_methods_supported"]
              and "plain" in metadata["code_challenge_methods_supported"]
              and READ_SCOPE not in metadata["scopes_supported"])

    def no_leak(self):
        done = subprocess.run(self.compose + ["logs", "--no-color"], capture_output=True, check=True, timeout=15)
        canaries = [secret for secret in self.canaries if len(secret) > 8]
        check(f"{self.slot} isolated logs lack tested secrets and private fixture canaries",
              all(secret.encode() not in done.stdout + done.stderr for secret in canaries))


def tool_value(reply):
    status, _, body = reply
    if status != 200 or "result" not in body:
        raise AssertionError(f"tool failed with status {status}")
    return json.loads(body["result"]["content"][0]["text"])


def verify(a, b):
    a.discovery()
    b.discovery()
    login_a, login_b = a.login("A"), b.login("A")
    check("deployments use independent signers, issuers and Auth subjects",
          a.config["P02_JWT_SECRET"] != b.config["P02_JWT_SECRET"] and a.auth != b.auth
          and claims(login_a)["sub"] != claims(login_b)["sub"])
    client_a, client_b = a.client(login_a, a.resource), b.client(login_b, b.resource)
    check("deployments use independent OAuth registrations", client_a != client_b)
    oauth_a = a.authorize(client_a, login_a, a.resource, negatives=True)
    token_a = oauth_a["access_token"]
    token_b = b.authorize(client_b, login_b, b.resource)["access_token"]
    for lab, token, expected in ((a, token_a, "Asia/Ho_Chi_Minh"), (b, token_b, "UTC")):
        check(f"{lab.slot} token hook issues the configured resource and application permission",
              claims(token).get("ielts_mcp_resource") == lab.resource
              and claims(token).get("ielts_mcp_permission") == READ_SCOPE)
        probe = lab.mcp("initialize", token, {"protocolVersion": "2025-11-25"})
        if probe[0] != 200:
            print(f"Initialization diagnostics: MCP HTTP {probe[0]}, Auth HTTP "
                  f"{request(lab.auth + '/user', bearer=token)[0]}, guard HTTP "
                  f"{lab.rpc(token, 'require_learner_read')}", flush=True)
        check(f"{lab.slot} authenticated MCP initializes",
              probe[0] == 200 and probe[2].get("result", {}).get("protocolVersion") == "2025-11-25")
        check(f"{lab.slot} only approved read tools",
              {t["name"] for t in lab.mcp("tools/list", token)[2]["result"]["tools"]}
              == {"health_check", "get_my_profile", "get_event_receipt"})
        check(f"{lab.slot} authenticated health check", tool_value(lab.call(token, "health_check")) == {"status": "ok"})
        check(f"{lab.slot} authorized profile has deployment-specific fixture value",
              tool_value(lab.call(token, "get_my_profile"))["timezone"] == expected)
        check(f"{lab.slot} authorized receipt with reused event ID",
              tool_value(lab.call(token, "get_event_receipt", {"event_id": OWN}))["event_id"] == OWN)
        check(f"{lab.slot} same-installation foreign receipt hidden",
              tool_value(lab.call(token, "get_event_receipt", {"event_id": OTHER})) is None)
        check(f"{lab.slot} authorized direct profile RPC", lab.rpc(token, "get_my_profile") == 200)
        check(f"{lab.slot} direct private schema denied", lab.rpc(token, "get_my_profile", schema="ielts_p021b") >= 400)
        check(f"{lab.slot} administrative RPC absent", lab.rpc(token, "execute_sql") == 404)
    for target, foreign, registered in ((a, token_b, client_b), (b, token_a, client_a)):
        check(f"{target.slot} rejects other installation bearer at MCP", target.mcp("tools/list", foreign)[0] == 401)
        check(f"{target.slot} rejects other installation bearer at RPC", target.rpc(foreign, "get_my_profile") == 401)
        status, _, _ = request(target.auth + "/oauth/authorize?" + urlencode({"client_id": registered,
                                                                             "redirect_uri": CALLBACK}))
        check(f"{target.slot} rejects foreign client configuration without callback", status == 400)

    other_client = a.client(login_a, a.resource)
    other_token = a.authorize(other_client, login_a, a.resource)["access_token"]
    check("two approved client registrations return the same learner profile",
          tool_value(a.call(other_token, "get_my_profile")) == tool_value(a.call(token_a, "get_my_profile")))
    for label, resource, permission, expected in (("wrong resource", b.resource, True, 401),
                                                   ("missing permission", a.resource, False, 403),
                                                   ("unapproved client", a.resource, None, 401)):
        client = a.client(login_a, resource, permission)
        token = a.authorize(client, login_a, resource)["access_token"]
        check(label + " fails closed at MCP", a.mcp("tools/list", token)[0] == expected)
        for operation, args in (("get_my_profile", {}), ("get_event_receipt", {"requested_event_id": OWN})):
            check(label + " denied by direct " + operation, a.rpc(token, operation, args) == 403)
    check("password token rejected at MCP and direct RPC",
          a.mcp("tools/list", login_a)[0] == 401 and a.rpc(login_a, "get_my_profile") == 403)
    prefix, signature = token_a.rsplit(".", 1)
    altered = prefix + "." + ("B" if signature[0] == "A" else "A") + signature[1:]
    check("invalid signature denied at both boundaries",
          a.mcp("tools/list", altered)[0] == 401 and a.rpc(altered, "get_my_profile") == 401)
    for tool, args in (("get_my_profile", {"learner_id": OWN}), ("execute_sql", {}), ("save_session", {})):
        check("unavailable operation or invalid arguments for " + tool,
              a.call(token_a, tool, args)[2].get("error", {}).get("code") == -32602)
    user_status, _, _ = request(a.auth + "/user", "PUT",
                                {"data": {"ielts_mcp_permission": READ_SCOPE, "learner_id": OTHER}}, login_a)
    check("learner-editable metadata cannot grant permission or override identity",
          user_status == 200 and a.rpc(login_a, "get_my_profile") == 403
          and tool_value(a.call(token_a, "get_event_receipt", {"event_id": OTHER})) is None)

    values = {"grant_type": "refresh_token", "client_id": client_a,
              "refresh_token": oauth_a["refresh_token"], "resource": a.resource}
    status, _, refresh = a.exchange(values)
    check("OAuth refresh rotates token and maintains application authorization",
          status in (200, 201) and refresh["refresh_token"] != values["refresh_token"])
    renewed = refresh["access_token"]
    a.canaries.extend([renewed, refresh["refresh_token"]])
    check("refresh preserves subject, client, live session and signed application claims",
          all(claims(token_a)[k] == claims(renewed)[k]
              for k in ("sub", "client_id", "session_id", "ielts_mcp_resource", "ielts_mcp_permission"))
          and a.rpc(renewed, "get_my_profile") == 200)
    status, _, _ = request(a.auth + "/user/oauth/grants?" + urlencode({"client_id": client_a}),
                           "DELETE", bearer=login_a)
    check("OAuth grant revoked", status in (200, 204))
    check("revoked refresh denied", a.exchange(values | {"refresh_token": refresh["refresh_token"]})[0] in (400, 401))
    check("revoked access denied before expiry at MCP and direct RPC",
          claims(renewed)["exp"] > time.time() and a.mcp("tools/list", renewed)[0] == 401
          and a.rpc(renewed, "get_my_profile") == 403)
    check("revoking one client preserves the other approved client",
          a.rpc(other_token, "get_my_profile") == 200 and b.rpc(token_b, "get_my_profile") == 200)
    a.no_leak()
    b.no_leak()


if __name__ == "__main__":
    directory, lab_id = Path(sys.argv[2]), sys.argv[3]
    try:
        verify(Lab(directory, lab_id, "a"), Lab(directory, lab_id, "b"))
    except (AssertionError, OSError, ValueError, KeyError, IndexError, TypeError, subprocess.SubprocessError) as error:
        raise SystemExit(f"OAuth verification stopped: {type(error).__name__}") from None
