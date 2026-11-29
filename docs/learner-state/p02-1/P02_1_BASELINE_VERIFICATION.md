# Baseline verification

Verified on 2026-11-29 in the `just_ielts_learning` checkout. The origin is `https://github.com/khanhpn308/just_ielts_learning.git`. The starting branch was `feat/v2-learner-state-p02` at `3b48563ed94f0af42ab4fd2d6ec979838f957bd0`. Created `feat/v2-learner-state-p02-1` at that exact commit. Local `main` resolves to `185a986e9e32a0f418fba2cec89d9c809d511f5a`. Release scope is the v2.0 development line, with v1.2.0 as the stable baseline.

The baseline commit has 24 paths in its parent diff: 12 P02 documents, seven runtime/configuration paths including the migration and ignore file, and five validation paths. All remain intact. The only pre-existing untracked path was `IELTS_v2_P00_Architecture.zip`. It remains untracked. Its SHA-256 is `35602aa739c954b506ec084ab01b68735d8a4f51bd6c00c3863d5ac618270b0e`. No branch was pushed or merged.

## Inspected repository paths

- Root [AGENTS.md](../../../AGENTS.md), [TUTOR.md](../../../TUTOR.md), and [SETUP.md](../../../SETUP.md).
- All seven P00 documents under `docs/learner-state/`: `ACCEPTANCE_CRITERIA.md`, `ARCHITECTURE.md`, `DATA_CONTRACT.md`, `EXISTING_STATE_AUDIT.md`, `IMPLEMENTATION_ROADMAP.md`, `REQUIREMENTS.md`, `SECURITY_MODEL.md`.
- All 14 P01 documents under `docs/learner-state/p01/`: `DATABASE_DESIGN.md`, `DATA_DICTIONARY.md`, `DECISION_LOG.md`, `ENTITY_RELATIONSHIP_DIAGRAM.md`, `EVENT_CONTRACT.md`, `INDEX_AND_QUERY_PLAN.md`, `MIGRATION_PLAN.md`, `P01_BASELINE_VERIFICATION.md`, `P01_IMPLEMENTATION_REPORT.md`, `REQUIREMENTS_TRACEABILITY.md`, `SECURITY_DESIGN.md`, `SRS_STORAGE_AND_FIXTURES.md`, `TEST_PLAN.md`, `TRANSACTION_DESIGN.md`. The P01 test runner also loads `fixtures/event-examples.json` and the versioned schemas under `schemas/v1/`. The SRS fixture is outside this work package's execution scope.
- All 12 P02 documents under `docs/learner-state/p02/`: `AUTHENTICATION_DESIGN.md`, `CONNECTIVITY_FEASIBILITY_REPORT.md`, `INFRASTRUCTURE_SETUP.md`, `P02_BASELINE_VERIFICATION.md`, `P02_DECISION_LOG.md`, `P02_IMPLEMENTATION_REPORT.md`, `P02_REQUIREMENTS_TRACEABILITY.md`, `RESTRICTED_GATEWAY_DESIGN.md`, `RLS_VALIDATION_REPORT.md`, `ROLE_AND_PRIVILEGE_MATRIX.md`, `SECRET_MANAGEMENT.md`, `SECURITY_TEST_REPORT.md`.
- `supabase/config.jsonc`, `supabase/.gitignore`, all three SQL migrations in `supabase/migrations/`, and `supabase/p02/{gateway.py,compose.yaml,.env.example,auth-grants.sql,init-roles.sql}`.
- `supabase/tests/{run-p01.sh,run-p02.sh,p02_http.py,p02_rls.sql,p02_catalog.sql,p02_fixtures.sql}`. P01 executed `p01_auth_stub.sql`, `p01_constraints.sql`, `p01_queries.sql`, and `validate_p01_schemas.py`.

Ubuntu 24.04.4 LTS on x86_64, Docker client and server 29.8.0, Compose v5.5.1, Python 3.12.3, Supabase CLI 3.4.0 via offline npx, and Codex CLI 0.172.0. The Docker context was local. One unrelated Compose project was running and was left alone. There were no tunnel-client processes, P02 containers, or open P02 loopback ports at preflight. [Test results](CONNECTIVITY_TEST_REPORT.md) · [Tunnel preflight](TUNNEL_CONNECTIVITY_REPORT.md)
