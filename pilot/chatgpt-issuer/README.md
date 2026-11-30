# ChatGPT issuer pilot — R02.1 local source

TRIGGER: Hosted Supabase OAuth authorization gate failed (2/5); prioritize ChatGPT Web. Use a maintained OAuth implementation, not custom token issuance.

APPLY: This is an isolated loopback prototype only: no Supabase connection, real user, remote OAuth registration, production credentials, persistent grants, public HTTPS, or MCP data access. The fixed native public client is for the local test, not ChatGPT. Use an independent synthetic password. The only resource is a fixed synthetic read endpoint. All keys, grants and sessions are ephemeral. Do not attach the existing OpenAI MCP tunnel to this issuer, proxy local port 8766 to the Internet, or use the existing production project. Only the separately opt-in temporary HTTPS mode below is intended for Quick Tunnel.

EXECUTE (WSL, Node.js 22 LTS or newer LTS):

    cd pilot/chatgpt-issuer
    npm install --package-lock-only --ignore-scripts --no-audit --no-fund
    npm ci --ignore-scripts --no-audit --no-fund
    npm run check
    bash start.sh

The exact owner-generated dependency lock is committed (24e1e26). Direct dependency is pinned to 9.12.2. Owner-operated local runtime smoke test passed; see readiness report. Dependency vulnerability audit remains pending. Start with a disposable worktree. No paid service required for this local test.

In a second terminal in the same directory, run `python3 smoke.py` and enter the same synthetic password. It performs real local authorization, login/consent, token exchange, exact resource read, wrong-resource rejection and revocation, using a cookie jar and manual redirects. It never follows the registered callback or prints credentials/tokens. A successful run is local synthetic issuer evidence only. Stop with Ctrl+C in the issuer terminal; all issuer state is discarded.

MUST READ: [pinned library source](https://github.com/panva/node-oidc-provider/tree/v9.12.2), [OpenAI Secure MCP Tunnel](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels), [ChatGPT readiness](../../docs/learner-state/p06/p06-6/CHATGPT_PROJECT_READINESS.md).

LIMIT: HTTP loopback cookies are intentionally not Secure; this implementation rejects non-loopback Host and proxy headers. Do not reuse the synthetic login or memory adapter for real access. HTTPS browser authorization is a separate requirement (the Secure MCP Tunnel does not rewrite the browser authorization endpoint). Actual ChatGPT callback/registration, durable issuer adapter, grant/session revocation integration, Supabase identity/delegation, MCP protocol compatibility, privacy and remote testing are open. Do not grant database administrator credentials to the tutor. No migrations or hosted configuration changes.

OUTPUT: Record the exact WSL test output and lockfile; stop on failed assertions. Next after successful local proof: choose a reviewed HTTPS hosting path, implement real consent/identity delegation and qualified read-only MCP. No write pilot until native authority is established.

## R02.2 — temporary HTTPS pilot (runtime pending)

The local mode on port 8766 is unchanged in purpose. HTTPS mode is opt-in via IELTS_PILOT_HTTPS_ORIGIN, restricted to an exact trycloudflare.com origin, binds only 127.0.0.1:8767, requires a new random 32-byte hex password, sets Secure/HttpOnly cookies, checks Host and edge HTTPS scheme, normalizes forwarded headers, bounds requests, and exits after 30 minutes. Local processes and cloudflared are in the trusted boundary; this is not proof of a cryptographically authenticated proxy. Only synthetic data, no Supabase or MCP learner data. No production or long-lived deployment. The owner has registered a Quick Tunnel to 8767 after isolating the environment. Run the same smoke test with HTTPS origin set; it additionally rejects insecure cookies and scheme changes. Verify actual remote runtime before proceeding. Stop issuer and Quick Tunnel when done. Quick Tunnel URLs are temporary and must not be committed or used for production. ChatGPT client registration/callback, durable grants and identity delegation remain open.
