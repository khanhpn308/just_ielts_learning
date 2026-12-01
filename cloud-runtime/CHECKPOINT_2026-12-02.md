# Cloud MCP Read — engineering checkpoint

Recorded: 2026-12-02, after the live ChatGPT Project progress-read test (ICT).
Status: CLOUD_MCP_READ_E2E_PASS (isolated synthetic pilot). WRITE_DISABLED.

## Resume coordinates

- Repository: `khanhpn308/just_ielts_learning`
- Live deployment branch: `feat/cloud-mcp-runtime`
- Accepted runtime commit: `3c0bdf7d911a59dccedd388e7338aaaa3a00f66c`
- Render deploy: `dep-dc7fp6mtlv9c73fjcso0`, verified live.
- This documentation-only checkpoint is kept on a separate branch to avoid redeploying the accepted service.
- Runtime: Render Free, Singapore; Node 24 and Python 3.12 Docker; auto-deploy from the runtime branch. Supabase Cloud is the persistent data plane. No laptop, WSL, localhost, or tunnel is required to serve the endpoint.

## Accepted evidence

Render application logs, excluding build/test logs (UTC):
| Event | Timestamp |
| --- | --- |
| CLOUD_AUTHENTICATED_READ_PILOT_READY; WRITE_DISABLED | 2026-12-01T16:58:39.740444222Z |
| PILOT_OAUTH token_grant_success | 2026-12-01T17:02:58.835985179Z |
| CLOUD_MCP_INITIALIZE | 2026-12-01T17:03:00.237897399Z |
| CLOUD_MCP_TOOLS_LIST | 2026-12-01T17:03:00.731894905Z |
| CLOUD_MCP_READ_OK get_progress_summary | 2026-12-01T17:04:03.913717326Z |

The learner supplied screenshots of a successful progress read in a new ChatGPT Project conversation, matching the live read log. This establishes hosted MCP discovery, OAuth token exchange and protected P05 progress readback. Do not confuse build-time test logs with hosted calls. The displayed data is synthetic pilot data, not a real learning history. The profile tool was implemented but a separate live profile-call acceptance is not established by the above log. No personal learning data, credentials, access tokens, or authorization codes are recorded here.

## Preserve accepted runtime

- `cloud-runtime/server.mjs` selects the cloud issuer when enabled.
- `cloud-runtime/issuer.mjs` uses the maintained oidc-provider and a fixed pilot owner/client/resource binding.
- `cloud-runtime/oidc-adapter.mjs`, `oidc-storage.py`, `oidc-storage.sql` implement encrypted OAuth artifact persistence using a dedicated restricted PostgreSQL role and private schema; TLS verify-full with the provisioned CA file. Storage has been initialized on Cloud; restart/refresh/revocation lifecycle is not fully qualified.
- `cloud-runtime/mcp-read.mjs` permits static initialize/tools/list before OAuth; every actual learner read requires a valid token, grant, native Supabase identity, and revalidation before disclosure.
- `cloud-runtime/native-read.mjs` delegates to the existing P05 read contract; no management connector or administrator credentials in the data plane.
- The previously failing password/CA/configuration issues were resolved. Do not recreate hosting, reset the database, repeat accepted CI, reintroduce a laptop tunnel, or rewrite working OAuth solely to resume this project.
- Pilot grant/native session lifetime is short (up to 15 minutes); reconnect may be needed. Render Free may sleep. Independent cold-start/read and long-lived refresh tests remain open. A pilot password was visible in user-supplied DevTools imagery; rotate it privately and revoke the affected sessions/grants before extending access. Never record secrets in Git.

## Next task: integrate Durable Save Engine into cloud MCP

Start from the accepted runtime commit, use a dedicated working branch for implementation, preserve the live read deployment until the write path is qualified. Existing A07 hosted synthetic save evidence is available from `feat/cloud-save` (recovery commit `e08907b`); integration checkpoint `52a725d388895c9fa320b01f3925ee6684133124`. Reopen the actual A07 runbook, native transport/auth/approval contracts and Workstream B UI contracts before editing. The prior A07 acceptance is separate from MCP write acceptance.

Required behavior:
1. Reuse the established durable writer, narrow roles, validated manifest/catalog, event identifiers, revision checks, idempotent receipts and reconciliation logic. Resolve immutable catalog delivery in the container without copying personal state or requiring laptop files.
2. Expose an authorized proposal/review workflow, render the exact immutable manifest and bind explicit human consent to learner, installation, session, digest and revision. Preserve independently trusted approval authority; do not manufacture consent or bypass A07 controls.
3. Connect confirmed saves to the durable engine on the cloud host. Never expose general SQL, admin credentials or unrestricted writes as MCP tools.
4. Demonstrate a real ChatGPT synthetic save, verified P05 readback and no duplication under retry; cancellation must cause no write. Unknown outcomes must reconcile rather than blindly retry. Keep existing read path working. Do not enable real learner writes before qualification.
5. Report completion only on actual cloud evidence. No unnecessary CI reruns or manual laptop dependencies.

## Outstanding beyond this next task

- ChatGPT MCP write and verified save E2E: NOT COMPLETE.
- Long-lived OAuth/session recovery and cold restart qualification: NOT COMPLETE.
- Real learner onboarding, production curriculum, multi-learner portable installation: NOT COMPLETE.
- Do not mark full MVP or production readiness as passed.
