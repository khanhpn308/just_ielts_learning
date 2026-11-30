# ChatGPT issuer pilot — R02.1 local source

TRIGGER: Hosted Supabase OAuth authorization gate failed (2/5); prioritize ChatGPT Web. Use a maintained OAuth implementation, not custom token issuance.

APPLY: This is an isolated loopback prototype only: no Supabase connection, real user, remote OAuth registration, production credentials, persistent grants, public HTTPS, or MCP data access. The fixed native public client is for the local test, not ChatGPT. Use an independent synthetic password. The only resource is a fixed synthetic read endpoint. All keys, grants and sessions are ephemeral. Do not attach the existing tunnel to this issuer, proxy this HTTP listener to the Internet, or use the existing production project.

EXECUTE (WSL, Node.js 22 LTS or newer LTS):

    cd pilot/chatgpt-issuer
    npm install --package-lock-only --ignore-scripts --no-audit --no-fund
    npm ci --ignore-scripts --no-audit --no-fund
    npm run check
    bash start.sh

Retain/review the generated lockfile and commit it separately before any deployment or reproducible release. Direct dependency is pinned to 9.12.2; transitive dependency lock generation is pending because the authoring environment could not reach npm. Owner-operated local runtime smoke test passed; see readiness report. Lockfile remains pending repository review. Start with a disposable worktree. No paid service required for this local test.

In a second terminal in the same directory, run `python3 smoke.py` and enter the same synthetic password. It performs real local authorization, login/consent, token exchange, exact resource read, wrong-resource rejection and revocation, using a cookie jar and manual redirects. It never follows the registered callback or prints credentials/tokens. A successful run is local synthetic issuer evidence only. Stop with Ctrl+C in the issuer terminal; all issuer state is discarded.

MUST READ: [pinned library source](https://github.com/panva/node-oidc-provider/tree/v9.12.2), [OpenAI Secure MCP Tunnel](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels), [ChatGPT readiness](../../docs/learner-state/p06/p06-6/CHATGPT_PROJECT_READINESS.md).

LIMIT: HTTP loopback cookies are intentionally not Secure; this implementation rejects non-loopback Host and proxy headers. Do not reuse the synthetic login or memory adapter for real access. HTTPS browser authorization is a separate requirement (the Secure MCP Tunnel does not rewrite the browser authorization endpoint). Actual ChatGPT callback/registration, durable issuer adapter, grant/session revocation integration, Supabase identity/delegation, MCP protocol compatibility, privacy and remote testing are open. Do not grant database administrator credentials to the tutor. No migrations or hosted configuration changes.

OUTPUT: Record the exact WSL test output and lockfile; stop on failed assertions. Next after successful local proof: choose a reviewed HTTPS hosting path, implement real consent/identity delegation and qualified read-only MCP. No write pilot until native authority is established.
