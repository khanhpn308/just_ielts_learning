# P06.6D — ChatGPT Project readiness checkpoint

## TRIGGER

Record the existing ChatGPT transport and issuer readiness without activating any learner-state plugin or modifying the approved baseline.

## MUST READ

- [P06.6 implementation plan](P06_6_IMPLEMENTATION_PLAN.md)
- [P02.1B compatibility matrix](../../p02-1/p02-1b/CLIENT_COMPATIBILITY_MATRIX.md)
- [Tunnel setup](../../p02-1/TUNNEL_SETUP.md), [authorization server compatibility](../../p02-1/AUTHORIZATION_SERVER_COMPATIBILITY.md), [ChatGPT configuration](../../p02-1/CHATGPT_PLUGIN_CONFIGURATION.md)
- [Codex local qualification](CODEX_LOCAL_QUALIFICATION.md)

## OBSERVED — 2026-11-30

The connected IELTS Tunnel Demo connector exposed echo, uppercase, and server-info tool definitions. A call to echo using a fixed non-personal synthetic string returned a transport error: tunnel-client has not been seen for 300 seconds. No successful tool result was returned; later demo calls were not attempted. Tool discovery does not establish runtime reachability. This observation does not identify the reason for the missing heartbeat or prove that any particular local process is stopped.

Current disposition: `P06_6D_BLOCKED_TUNNEL_NOT_REACHABLE`. Earlier P02.1A transport success is historical only. The P02.1B hosted learner OAuth issuer qualification remains open independently. No user account or workspace entitlements have been verified in this checkpoint.

## EXECUTE WHEN PREREQUISITES EXIST

1. Restore the previously authorized demo runtime through the existing owner-controlled setup, then re-run only non-personal demo discovery and calls in the intended Project. Verify runtime readiness independently; do not infer it from a connector listing.
2. Establish an approved eligible client and the previously required issuer and restricted learner data-plane contract before learner-state access. Do not substitute demo auth or a generic bearer for the hosted issuer requirements.
3. Qualify scoped synthetic reads and exact receipt read-back before a separately approved native write pilot. Record actual client/build, installation, resource, owner-bound scope, native interaction and read results. Keep independent model-context and client cache/trace limitations explicit.
4. If unavailable, retain the existing private file/checkpoint learning workflow without labeling it an authoritative database save. P06.6C synthetic results do not satisfy AC-15/17 or hosted acceptance.

## LIMIT / OUTPUT

No runtime startup, configuration modification, credential acquisition, public ingress, new deployment, real learner-state call or production write was performed. Continue other independent adapter work where feasible. Do not claim a live ChatGPT learner-state connection or ask for secrets in chat.


## Real ChatGPT Web pilot — 2026-11-30

Supersedes the earlier tunnel connectivity observation, not the earlier hosted issuer blocker. The owner restored the embedded MCP stub in WSL with tunnel-client 0.0.21. In the intended ChatGPT Project, actual echo, uppercase and server_info tool calls returned the expected synthetic results (3/3). This proves demo transport only. The owner created a separate Free Singapore project named just-ielts-pilot, with automatic table grants disabled and automatic RLS enabled. The management connector reported ACTIVE_HEALTHY; a read-only query found PostgreSQL 17.12, zero application tables in checked schemas, zero Auth users and no migrations. The management connector is not the learner data plane. The owner enabled OAuth, with dynamic registration off and a manual public synthetic client using a localhost callback and token auth method none. Owner-provided discovery output advertised both S256 and plain. Read-only schema inspection found oauth_authorizations.resource but not sessions.resource. Upstream auth issue #2610 and PR #2894 remained open when checked.

The owner ran five HTTPS authorization endpoint requests without following redirects, login, approval or token exchange. Observed: valid S256 + proposed resource redirected to consent with an authorization ID; plain PKCE, missing resource and a different HTTPS resource also redirected to consent with authorization IDs; malformed relative resource redirected to the exact registered callback with invalid_request and no authorization ID. Against the project's predeclared strict authorization-stage policy: 2/5 PASS, 3/5 FAIL. These are owner-supplied real endpoint observations, not a token issuance or exploit test. RFC 8707 alone does not require every generic OAuth deployment to reject omitted resources; the stricter requirement is a project policy. No access token or real learner data was used. Do not equate a pending authorization request with an issued grant.

Disposition: CHATGPT_DEMO_TRANSPORT_PASS / HOSTED_SUPABASE_ISSUER_AUTHORIZATION_GATE_FAIL. Prioritize ChatGPT Web over other client expansion. Preserve the pilot project and existing production project; do not apply learner migrations or enable remote learner operations until a conforming issuer and restricted data plane are established. Evaluate the previously documented maintained separate issuer fallback (e.g. oidc-provider) and a browser-reachable HTTPS consent route; do not write a bespoke token issuer or relax the acceptance gates to force connectivity. Supabase remains the database; the identity/delegation and revocation integration must be separately validated. No deployment, cost or new public endpoint authorized by this checkpoint. Next: evaluate minimal supported issuer and hosting configuration within the existing no-extra-cost constraint, then actual synthetic read pilot. AC-15/17/18 remain open.


## R02.1 — local alternative issuer implementation (runtime pending)

Added [local issuer pilot](../../../../pilot/chatgpt-issuer/README.md) with exact oidc-provider 9.12.2, S256-only and exact resource authorization policy, separate synthetic login/consent, opaque scoped token read and revocation smoke test. Loopback-only and ephemeral, no real identity or Supabase connection. npm registry inaccessible from authoring environment; dependency lock and WSL runtime evidence pending. No tunnel switch, production change, public deployment or live capability activation. This does not close the hosted authorization blocker. User requested ChatGPT Web first; no further Codex/Gemini expansion.


## R02.1 — owner-operated WSL runtime evidence (2026-11-30)

The owner supplied terminal screenshots from checkout f79c804: Node v24.22.3, npm 11.19.1, lockfile generation, npm ci (40 packages), node --check successful. Initial start rejected an invalid-length synthetic password and the smoke client could not connect; owner restarted and subsequently supplied the complete smoke output with 32 PASS markers, no FAIL markers, and RESULT LOCAL_SYNTHETIC_ISSUER_PASS. Evidence covers S256-only discovery; plain, missing, foreign and malformed resource rejection; no bearer rejection; scripted login, consent denial and approval; exact callback state; foreign token resource rejection; access and refresh issuance; scoped synthetic resource read; refresh expansion rejection; access token revocation. No actual ChatGPT authorization or Supabase learner access, no positive refresh or restart persistence proof, no actual human-facing browser consent qualification. Owner evidence is not independent execution by the assistant. The lockfile exists locally but is not yet reviewed or committed. Next retain exact dependency lock, evaluate browser-reachable HTTPS issuer route, then configure separate synthetic ChatGPT OAuth client and MCP read-only pilot. Do not expose current loopback prototype as-is. No paid service, hosted database write or tunnel switch performed.



## R02.2 — temporary HTTPS pilot (runtime pending)

The local mode on port 8766 is unchanged in purpose. HTTPS mode is opt-in via IELTS_PILOT_HTTPS_ORIGIN, restricted to an exact trycloudflare.com origin, binds only 127.0.0.1:8767, requires a new random 32-byte hex password, sets Secure/HttpOnly cookies, checks Host and edge HTTPS scheme, normalizes forwarded headers, bounds requests, and exits after 30 minutes. Local processes and cloudflared are in the trusted boundary; this is not proof of a cryptographically authenticated proxy. Only synthetic data, no Supabase or MCP learner data. No production or long-lived deployment. The owner has registered a Quick Tunnel to 8767 after isolating the environment. Run the same smoke test with HTTPS origin set; it additionally rejects insecure cookies and scheme changes. Verify actual remote runtime before proceeding. Stop issuer and Quick Tunnel when done. Quick Tunnel URLs are temporary and must not be committed or used for production. ChatGPT client registration/callback, durable grants and identity delegation remain open.


## R02.2 verified; R02.3 ChatGPT synthetic OAuth discovery (runtime pending)

Owner-provided WSL screenshot for 0adb433 shows RESULT HTTPS_SYNTHETIC_ISSUER_PASS, 33 PASS markers and no failures. HTTPS full scripted consent/code/token/read/revocation round trip and cookie checks succeeded. Quick Tunnel established after clearing inherited environment; no claim of production proxy assurance. Exact dependency lock committed at 24e1e26. Actual ChatGPT OAuth, positive refresh, durable grant storage, real identity and database data plane remain unverified.

Added a bounded synthetic MCP probe to the temporary HTTPS issuer at /pilot-resource, with protected-resource metadata, read-only get_pilot_status tool, no arguments, token validation on every call and tool-level auth challenge. Discovery is anonymous; protected tool data is fixed synthetic data. No real DB or credentials. This intentionally uses the existing temporary HTTPS path to isolate OAuth client behavior from the OpenAI tunnel; the private OpenAI MCP tunnel remains untouched and is still preferred for the real learner data plane. The default client is the local smoke client only; optional IELTS_CHATGPT_CALLBACK config switches to one predefined public web client ielts-chatgpt-web-pilot using the exact ChatGPT callback URI shown by its management page. Do not guess the callback or enable unrestricted dynamic registration. See https://developers.openai.com/plugins/build/auth and https://developers.openai.com/plugins/deploy/connect-chatgpt. Client selection UI, exact callback, and actual ChatGPT model call remain pending. The probe is deliberately minimal, not a general MCP implementation or production authorization service. Stop after testing and do not attach actual learner data. No source changes outside pilot and readiness docs.


## R02.3 browser interaction correction (2026-11-30)

Owner screenshots demonstrate actual ChatGPT OAuth discovery, manual public client configuration and redirect to the synthetic HTTPS login page at checkpoint 1f283dc. Submitting the browser form returned pilot_request_rejected before consent. Root-cause candidate: HTML Referrer-Policy no-referrer can make browser navigation POST Origin null (https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Referrer-Policy), whereas the earlier Python smoke explicitly set Origin. Change HTML only to same-origin, preserving strict Origin, content-type, CSRF and interaction binding checks, and no cross-origin Referer. Add fixed-category diagnostics without URL, credential, cookie, code or token data; add smoke assertion of the HTML header. Browser retry required; no claim that the underlying cause is confirmed. Restart invalidates prior ephemeral interaction; begin a fresh ChatGPT flow. No database or production modification.


## R02.3 browser consent observation and diagnostic checkpoint

Owner screenshot after cada3ba confirms browser login reached consent with exact client ielts-chatgpt-web-pilot, exact pilot resource and requested openid learner:read. Owner reports first Approve had no visible response, second returned pilot_request_rejected; issuer log interaction_state. Pinned oidc-provider v9.12.2 authorization/resume.js destroys interaction after resume; provider.js getInteraction rejects missing cookie, missing interaction, missing session or principal mismatch. Duplicate submission after consumed interaction is plausible, not confirmed; no evidence of actual token exchange or authenticated ChatGPT tool call yet. Earlier cloudflared connection refused entries predate consent and overlap with restart, not proof of failure at consent. First inspect existing ChatGPT connection before restarting (restart invalidates grants). Added fixed-label authorization, grant, consent and authenticated tool diagnostics plus non-replay 409 recovery response; no secret or raw provider context logged. Runtime pending. No authorization requirements weakened and no database changes.


## R02.3 — actual ChatGPT Web OAuth synthetic read PASS (2026-11-30)

After the browser interaction diagnostic checkpoint 6af923e, the owner supplied ChatGPT Web plugin screenshot showing 'Primary is now connected'. The current intended ChatGPT Project conversation exposed the IELTS OAuth Pilot get_pilot_status tool. Assistant invoked it with empty arguments and received structuredContent {"status":"OK","synthetic":true,"subject":"synthetic-learner","scope":"learner:read"} and matching serialized text. This is an actual authenticated ChatGPT Web MCP call, not a CI simulation or direct HTTP probe. Exact running checkout was not independently inspected in this final step; the owner had been instructed to use 6af923e. Scope: temporary HTTPS issuer and fixed synthetic tool, single synthetic identity, direct Quick Tunnel path. No learner database access, native save, durable authorization state, successful refresh, remote revocation, or cross-owner proof claimed. The earlier consent issue did not recur in the successful owner-reported connection; precise prior cause remains unconfirmed. P02.1B original Supabase issuer gate remains failed, while this alternative issuer path has demonstrated actual synthetic client compatibility. AC-15 full learner-state acceptance remains open. Next: qualified identity/delegation and restricted Supabase pilot read, then trusted save and recovery. Preserve production and avoid exposing real learner data through the temporary public prototype. No paid service or database mutation in this step.


## R03.1 — hosted P01–P05 inert baseline deployed

See [R03 hosted pilot report](../../../../pilot/chatgpt-issuer/R03_HOSTED_INTEGRATION.md). Actual isolated Supabase Cloud migration 20261130160342 succeeded; separate checks confirmed 19 canonical tables, 18 forced-RLS owner tables, zero users/profiles/events/installation/permits and disabled P05/P03 client execute. Managed auth schema grants are ineffective for the IELTS roles, so hosted identity/delegation is BLOCKED, not bypassed. Added operator read-only SQL preflight and local Auth identity probe source (runtime pending). No P06 deployment, learner data, runtime permissions, production project or tunnel changes. Do not use management connector as learner data plane. Reconcile the aggregate migration history before CLI push.
