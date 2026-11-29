# OAuth security test report

## Reproduce locally

Run the following from the repository root. Stop any existing overlapping P02.1 pilot first using its own runbook after checking ownership. Never point these scripts at a hosted project.

```bash
bash supabase/tests/run-p01.sh
bash supabase/tests/run-p02.sh --codex
bash supabase/p02-1/p02-1b/run.sh
```

P02.1 lifecycle commands used the unchanged `supabase/p02-1/pilot.sh` runner with start, restart-gateway, test-upstream-outage, status and down. The prior `diagnose` evidence remains historical for the form/JSON mismatch. P02.1B reran normal form authorization and verified the omitted value in pinned source. The raw accepted-mismatch diagnostic was not rerun.

## Fresh regression evidence

| Suite | Result |
|---|---|
| P01 | 45 PostgreSQL assertions and schema validation for 16 event types, 28 negative cases and receipt/committed envelopes. PostgreSQL 17.12 on the schema runner. |
| P02 | 70 PostgreSQL assertions and 95 named checks on Supabase PostgreSQL 17.6, GoTrue 2.199.0, PostgREST 14.18. Codex CLI 0.172.0 authenticated and read its own profile and receipt. It saw a null foreign receipt and could not invoke SQL or administration. |
| P02.1 lifecycle | Loopback startup, readiness, restart, upstream outage fail-closed response, restoration and teardown passed. |
| P02.1B | 111 passing named checks, including two provisioning checks. Both installations accepted own tokens and rejected foreign tokens at MCP and RPC. Local signed-resource, permission, client, refresh and pre-expiry revocation checks passed. |

Gitleaks 8.30.1 found no leaks in the P02.1 documentation and source trees or the tracked diff. Git excludes local learner state, local P02 credentials, root env files, Supabase local env files and generated Supabase link metadata. Fresh lab logs passed token, authorization code, PKCE verifier, synthetic account and private payload canaries. Static scans cover the changed application artifacts.

## Coverage boundaries

- The baseline covers missing/invalid credentials, invalid signature, signed issuer/audience/expiry and role controls, forged subject/role/owner, metadata, SQL/administration, private-schema access, malformed or duplicate-key JSON and oversized bodies.
- The OAuth proof exercises real discovery, registered exact callbacks, malformed resource rejection, missing PKCE challenge, invalid and missing verifier, code replay denial, granted learner identity, two-client consistency, application permission, RPC authorization, refresh and session revocation.
- The local RPC code and gateway are synthetic-only. The guard has a narrow owner-scoped RLS policy on Auth sessions in the lab. The hosted privilege model or equivalent revocation mechanism must be verified separately. Refresh and revocation rely on the live session and approved client grant.
- A browser consent UI, hosted signing and issuer behavior, private plugins, rate-limit enforcement, concurrent code replay, exact hosted OAuth client behavior and writes remain unexecuted. Plain PKCE is still advertised by the pinned GoTrue issuer.

[Resource binding analysis](OAUTH_RESOURCE_BINDING_ANALYSIS.md) · [P02 test design](../../p02/SECURITY_TEST_REPORT.md) · [Historical P02.1 assertions](../SECURITY_REGRESSION_REPORT.md)
