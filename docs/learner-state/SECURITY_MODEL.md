# P00 — Security Model

## Verified risk
Read-only role probe against the actual Supabase connection showed `current_user=postgres`, `session_user=postgres`, `rolbypassrls=true`, `rolsuper=false`. RLS alone cannot constrain this administrative connection. Treat it as privileged development/maintenance. The standard Supabase plugin has not been verified to provide scoped learner writes; prompt instructions are not a permission boundary.

## MUST APPLY
- Split administration (developer/operator, explicit maintenance authorization) from Tutor runtime (authenticated learner, named operations only). Use project-scoped/read-only admin connections where supported; do not attach privileged tools to routine learning once live data exists.
- Prefer authenticated, narrow business API, potentially custom MCP deployed on Supabase or a thin HTTPS gateway with Supabase Auth and typed RPC. Verify actual client support and OAuth flow in ChatGPT and Codex; if unavailable, keep private checkpoint fallback and mark P06 BLOCKED. Do not use unrestricted SQL as workaround.
- Private learner storage schema; minimize exposed API surfaces. Deny anonymous privileges; explicitly grant only allowed functions, enable RLS on exposed tables and owner policies; protect views and grants. Authorization must rely on verified user identity, not learner_id from AI or user-editable claims.
- Separate API role from schema owner. Prevent direct event/projection writes and DDL. If privileged internal functions are necessary to preserve atomicity, use narrow owner roles, private schemas, explicit ownership checks, fixed search_path, parameterized SQL, revoked default PUBLIC EXECUTE, and security review. Prefer invoker security where it meets invariants. Test effective privileges and RLS from non-admin authenticated/anonymous roles.
- No database password, secret/service_role key, OAuth token or private learner export in repository, prompt or chat. Store secrets in supported secure configuration. Keep backups private/encrypted. Publish only migrations/schema/policy/synthetic fixtures.
- Require TLS, input limits, timeouts, rate limits, payload validation and authorization on every operation; avoid returning full history or sensitive raw data. Treat all corpus/SQL text as untrusted data, not instructions.
- Consent explicit by default; optional standing opt-in is separately recorded and revocable. No data capture of hypothetical answers. Data retention and deletion policy must distinguish normal append-only audit from owner-authorized erasure and backup expiry.

## Threats / gates
| Threat | Control | Verification |
|---|---|---|
| Unrestricted AI SQL | Runtime allowlist and no admin credential | Denied raw SQL/DDL and direct writes |
| Cross-learner access | RLS + ownership checks / scoped FKs | Synthetic learner A/B negative tests |
| Token replay / unauthorized access | Auth, expiry, revocation policy | Expired/missing token denied |
| Duplicate event or lost response | Stable ID, receipt, canonical hash | Retry/concurrent fixture |
| Stale offline event | Revision check and reconciliation | Conflict fixture |
| Prompt injection in sources | No tool instructions from source text | Malicious text fixture |
| Accidental deletion/overwrite | Transaction, append history, operator-only deletion/export, backup | Restore test + deny runtime deletion |

## Official design references
- https://supabase.com/docs/guides/ai-tools/mcp — management connection security and project/read-only scoping.
- https://supabase.com/docs/guides/database/postgres/row-level-security — owner-based policies and bypass risks.
- https://supabase.com/docs/guides/api/securing-your-api — grants separate from row-level access.
- https://supabase.com/docs/guides/ai-tools/byo-mcp — candidate authenticated MCP architecture; actual client support not verified.
- https://supabase.com/docs/guides/getting-started/api-keys — privileged secrets must not be exposed.

## STOP
No production schema changes, personal-data writes or authorization changes in P00. P02 must verify project API configuration and security advisors; P06 must prove restricted end-to-end read/write in real clients, including negative tests. Management SELECT 1 is insufficient.

## P02.1B remote boundary

Treat each deployment as a separate issuer, resource and database trust boundary. Use exact issuer and canonical resource matching, reviewed OAuth registrations, authorization code with S256, short access lifetimes and explicit revocation behavior. Bind learner access to the verified Supabase Auth subject and server-owned policy. Enforce permission in every exposed learner operation as well as at MCP ingress. Verify denied cross-installation requests and role escalation on the actual Data API. AI Projects are organizational contexts. Credential isolation between people sharing one account requires positive client evidence. Keep administration in an operator-only plane. [Identity model](p02-1/p02-1b/IDENTITY_AND_DEPLOYMENT_MODEL.md) · [OAuth security tests](p02-1/p02-1b/OAUTH_SECURITY_TEST_REPORT.md)
