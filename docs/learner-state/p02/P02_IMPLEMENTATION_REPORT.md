# P02 implementation report

P02 passed local validation on `feat/v2-learner-state-p02`, which was already checked out at the approved P01 commit `ab68a6ab82483fb244f0334083457c15b2baf890`. The P01 suite and CLI validation passed. The lab ran genuine Supabase PostgreSQL 17.6, GoTrue v2.199.0 and PostgREST v14.18. Each of two independently authenticated synthetic users could fetch only their own profile and receipt. The fixed gateway allowlist contains three read-only operations. There were 70 PostgreSQL checks and 95 additional named checks in the successful P02 run.

| Area | Evidence |
| --- | --- |
| Baseline and P01 regression | [Baseline verification](P02_BASELINE_VERIFICATION.md) |
| Genuine stack, pinned tools, migration history and usage | [Infrastructure setup](INFRASTRUCTURE_SETUP.md) |
| Auth and effective access | [Authentication design](AUTHENTICATION_DESIGN.md) · [Role and privilege matrix](ROLE_AND_PRIVILEGE_MATRIX.md) · [RLS results](RLS_VALIDATION_REPORT.md) |
| Bounded operations | [Gateway design](RESTRICTED_GATEWAY_DESIGN.md) |
| Actual clients | [Connectivity feasibility](CONNECTIVITY_FEASIBILITY_REPORT.md). Codex CLI app-server verified for authenticated local discovery and read, foreign receipt denial and administrative denial. ChatGPT Project blocked on endpoint, OAuth and account capability. |
| Security tests and scoped advisor equivalents | [Security test report](SECURITY_TEST_REPORT.md). Platform ownership, broad defaults and bypass roles were reviewed. Hosted checks remain a deployment prerequisite. |
| Credentials and production safety | [Secret management](SECRET_MANAGEMENT.md). Production project `just-ielts-progress` was never contacted by the tests. Zero production changes, zero hosted resources and no deploy, push, merge or Tutor cutover. |
| Remaining gates | [P02 traceability](P02_REQUIREMENTS_TRACEABILITY.md) · [Decision log](P02_DECISION_LOG.md). AC-15 remains open and no independent acceptance is claimed. |

## Reproduce

```bash
bash supabase/tests/run-p01.sh
npx --offline --yes supabase@3.4.0 config validate --agent no
bash supabase/tests/run-p02.sh --codex
```

The last command provisions local synthetic users, asserts all four network bindings, tests both ownership directions, runs the actual Codex probe, checks logout and scans the service logs. It removes its Compose resources at exit. No application credentials appear in report output.

## Artifact inventory

```text
docs/learner-state/p02/P02_BASELINE_VERIFICATION.md
docs/learner-state/p02/INFRASTRUCTURE_SETUP.md
docs/learner-state/p02/AUTHENTICATION_DESIGN.md
docs/learner-state/p02/ROLE_AND_PRIVILEGE_MATRIX.md
docs/learner-state/p02/RLS_VALIDATION_REPORT.md
docs/learner-state/p02/RESTRICTED_GATEWAY_DESIGN.md
docs/learner-state/p02/CONNECTIVITY_FEASIBILITY_REPORT.md
docs/learner-state/p02/SECURITY_TEST_REPORT.md
docs/learner-state/p02/SECRET_MANAGEMENT.md
docs/learner-state/p02/P02_REQUIREMENTS_TRACEABILITY.md
docs/learner-state/p02/P02_DECISION_LOG.md
docs/learner-state/p02/P02_IMPLEMENTATION_REPORT.md
supabase/.gitignore
supabase/migrations/20261129032900_p02_restricted_runtime.sql
supabase/p02/.env.example
supabase/p02/compose.yaml
supabase/p02/init-roles.sql
supabase/p02/auth-grants.sql
supabase/p02/gateway.py
supabase/tests/p02_catalog.sql
supabase/tests/p02_fixtures.sql
supabase/tests/p02_http.py
supabase/tests/p02_rls.sql
supabase/tests/run-p02.sh
```

Review the intended ChatGPT account and Project with the owner before investing in work that depends on both clients. If the Project supports the required custom connection, authorize a synthetic remote or tunneled OAuth pilot. Verify both users against the same named operations before selecting a hosted design. Confirm how the hosted operator can supply the Auth-owned grants, then reproduce security checks on the approved isolated target. Production deployment and P09 acceptance are separate decisions.

`P02_BLOCKED`
