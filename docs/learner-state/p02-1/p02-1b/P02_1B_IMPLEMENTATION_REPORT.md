# P02.1B implementation report

## Baseline and preserved artifacts

At implementation preflight, the checkout was `just_ielts_learning` on branch `feat/v2-learner-state-p02-1`. Local HEAD was the approved P02 parent `3b48563ed94f0af42ab4fd2d6ec979838f957bd0`. Local `main` is `185a986e9e32a0f418fba2cec89d9c809d511f5a` and is an ancestor. Origin points to `khanhpn308/just_ielts_learning`. Stable release is v1.2.0 and the target is v2.0.

The 15 original P02.1 reports, four initial pilot files and untracked `IELTS_v2_P00_Architecture.zip` matched preflight checksums. The historical P01/P02 documents, tracked migrations, event schemas, active Tutor, legacy state paths and canonical corpus are unchanged. During implementation, no files were staged or committed. There were no production changes, hosted infrastructure, model API calls, billing changes, push or merge. The later review handoff records branch publication separately. [Owner's P02.1A evidence](P02_1A_VERIFIED_EVIDENCE.md)

## Architecture and scope

Update seven P00 files with ADR-08, FR-17/18, NFR-11–14 and AC-16–19. Keep existing requirements and evidence at their original scope. Choose independent project ownership, project Auth subjects, a common restricted business interface and pinned material access. The local prototype adds a private authorization policy, signed application claims and guarded RPCs. It reuses the original P02 read implementations. All 18 personal tables retain forced RLS. The overlay requires no change to P01 personal table structure or event semantics.

Prefer project-owned stateless Supabase Edge Functions assuming a conforming issuer and trusted consent UI can be configured within Free-tier limits. Keep Supabase Auth for identity in the tested local design. For hosted OAuth, the pinned implementation remains blocked by stock resource-binding and scope behavior and plain PKCE availability. A hook can carry an operator-defined application grant. The hook cannot supply the missing request-to-grant binding. Current vendor guidance establishes intended architecture and pricing only. [Resource analysis](OAUTH_RESOURCE_BINDING_ANALYSIS.md) · [Hosted feasibility](HOSTING_FEASIBILITY_MATRIX.md) · [Cost](ZERO_COST_FEASIBILITY.md)

## Runtime and gate results

P01 passed 45 PostgreSQL assertions and JSON Schema validation, including 16 event types and 28 negative cases. P02 passed 70 PostgreSQL assertions and 95 named checks, including actual Codex 0.172.0 bearer discovery, own profile/receipt and negative tool calls. P02.1 startup, restart, outage recovery and teardown passed. P02.1B emitted 111 passing named checks including two synthetic provisioning checks. The two actual local installations each accepted their own authorization and rejected the other installation's bearer at MCP and direct RPC. Each authorization server denied the other installation's registered client ID. Reused event IDs remained independent. The guarded RPCs also denied wrong-resource, missing-permission and unapproved-client credentials. OAuth refresh and before-expiry revocation passed. Gitleaks 8.30.1 reported zero leaks in the scoped scans. Docker 29.8.0 and Compose 5.5.1 ran the local labs. Supabase CLI 3.4.0 help verified the conditional hosted command syntax. [Reproduction and test detail](OAUTH_SECURITY_TEST_REPORT.md) · [Isolation detail](INDEPENDENT_DEPLOYMENT_ISOLATION.md)

| Gate | Status |
|---|---|
| A. Architecture alignment | Passed in the worktree. Owner-approved distribution model traced to new IDs. |
| B. OAuth feasibility | Local read proof passes. Hosted RFC 8707 binding, S256-only issuer and a browser consent UI remain blocked. |
| C. Platform independence | Common contract and per-client adapters designed. Codex is verified on loopback bearer transport. ChatGPT has historical transport-only proof. Antigravity, Gemini Chat Custom Apps where eligible and Gemini CLI are documented only. |
| D. Independent deployments | Two genuine isolated installations passed. Hosted independent installs remain for later packages. |
| E. Hosted feasibility | Edge preferred conditionally. Free quotas documented. Hosted HTTPS, issuer and consent are unverified. |
| F. Regression and safety | Applicable local regressions and canaries passed. Remote runtime tests remain open. |

Read capabilities use `health_check`, `get_my_profile` and `get_event_receipt`. Preserve the event idempotency, consent and receipt requirements for future shared writes. AC-15 remains open until actual cross-client write, receipt and read-back. [MCP contract](UNIVERSAL_MCP_CONTRACT.md) · [Materials strategy](LEARNING_MATERIAL_ACCESS_CONTRACT.md) · [Per-client matrix](CLIENT_COMPATIBILITY_MATRIX.md)

## Exact artifact inventory

All 19 deliverables are under `docs/learner-state/p02-1/p02-1b/`.

1. [P02_1A_VERIFIED_EVIDENCE.md](P02_1A_VERIFIED_EVIDENCE.md)
2. [ARCHITECTURE_CHANGE_IMPACT.md](ARCHITECTURE_CHANGE_IMPACT.md)
3. [UNIVERSAL_DEPLOYMENT_ARCHITECTURE.md](UNIVERSAL_DEPLOYMENT_ARCHITECTURE.md)
4. [ARCHITECTURE_DECISION_RECORD.md](ARCHITECTURE_DECISION_RECORD.md)
5. [IDENTITY_AND_DEPLOYMENT_MODEL.md](IDENTITY_AND_DEPLOYMENT_MODEL.md)
6. [CLIENT_COMPATIBILITY_MATRIX.md](CLIENT_COMPATIBILITY_MATRIX.md)
7. [OAUTH_RESOURCE_BINDING_ANALYSIS.md](OAUTH_RESOURCE_BINDING_ANALYSIS.md)
8. [SUPABASE_OAUTH_COMPATIBILITY.md](SUPABASE_OAUTH_COMPATIBILITY.md)
9. [HOSTING_FEASIBILITY_MATRIX.md](HOSTING_FEASIBILITY_MATRIX.md)
10. [PORTABLE_DEPLOYMENT_DESIGN.md](PORTABLE_DEPLOYMENT_DESIGN.md)
11. [LEARNING_MATERIAL_ACCESS_CONTRACT.md](LEARNING_MATERIAL_ACCESS_CONTRACT.md)
12. [UNIVERSAL_MCP_CONTRACT.md](UNIVERSAL_MCP_CONTRACT.md)
13. [INDEPENDENT_DEPLOYMENT_ISOLATION.md](INDEPENDENT_DEPLOYMENT_ISOLATION.md)
14. [OAUTH_SECURITY_TEST_REPORT.md](OAUTH_SECURITY_TEST_REPORT.md)
15. [ZERO_COST_FEASIBILITY.md](ZERO_COST_FEASIBILITY.md)
16. [OWNER_SETUP_REQUIREMENTS.md](OWNER_SETUP_REQUIREMENTS.md)
17. [P02_1B_REQUIREMENTS_TRACEABILITY.md](P02_1B_REQUIREMENTS_TRACEABILITY.md)
18. [P02_1B_DECISION_LOG.md](P02_1B_DECISION_LOG.md)
19. `P02_1B_IMPLEMENTATION_REPORT.md` (this file)

P00 updates are `docs/learner-state/ACCEPTANCE_CRITERIA.md`, `ARCHITECTURE.md`, `DATA_CONTRACT.md`, `EXISTING_STATE_AUDIT.md`, `IMPLEMENTATION_ROADMAP.md`, `REQUIREMENTS.md` and `SECURITY_MODEL.md` in that same P00 directory.

Prototype files are `supabase/p02-1/p02-1b/authorization.sql`, `compose.yaml`, `gateway.py`, `run.sh` and `test_oauth.py` in that directory. Two existing files add reuse points: `supabase/p02/gateway.py` and `supabase/tests/p02_http.py`.

## External review handoff

Fresh local reruns passed P01 (45 PostgreSQL assertions and 28 negative schema cases), P02 (70 SQL assertions and 95 named checks with live local Codex reads), P02.1 (38 diagnostic checks plus lifecycle checks), and P02.1B (111 named checks). The review copy uses the ordinary OAuth exchange in the legacy diagnostic. The earlier resource mismatch stays recorded in the historical report. Machine-specific paths were replaced with portable references. The P00 ZIP stays outside the review commit.

## Owner checkpoint and P02.1C sequence

1. Verify an issuer version that enforces RFC 8707 grant binding and S256. Confirm exact discovery and callback behavior and the hosted database session/permission boundary.
2. Confirm an eligible Free project slot, selected region, trusted HTTPS consent UI and existing client account entitlements. Approve a separate synthetic project before provisioning. If the issuer or UI requires paid infrastructure, stop.
3. Run isolated hosted discovery, authorization, resource rejection, direct RPC denials and computer-off reads. Then test the intended ChatGPT Project and Codex. Test Antigravity, eligible Gemini Chat and Gemini CLI separately and record limitations without removing targets.
4. Review actual spending/quotas. Request separate approval for any synthetic write and receipt exercise. Keep AC-15 open until the required evidence exists.

[Owner setup and commands](OWNER_SETUP_REQUIREMENTS.md) · [Requirements traceability](P02_1B_REQUIREMENTS_TRACEABILITY.md)

`P02_1B_BLOCKED`
