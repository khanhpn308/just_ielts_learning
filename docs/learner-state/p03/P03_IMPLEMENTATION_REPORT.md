# P03 implementation report

## Baseline

Created `feat/v2-learner-state-p03` at P02.1B commit `484b433da7573a48b4d7cac3bb276549fc2a66d2`. Verified `main` at `185a986e9e32a0f418fba2cec89d9c809d511f5a` and origin `https://github.com/khanhpn308/just_ielts_learning.git`. A read-only `git ls-remote` verified the same main, parent and S1 tips on origin. Before switching, the S1 branch pointed to `6bd75ca0be0f398f164dc611db8d19880ce507e4` and the working tree contained only the untracked P00 ZIP. The ZIP SHA-256 is `35602aa739c954b506ec084ab01b68735d8a4f51bd6c00c3863d5ac618270b0e`. S1 and its dependencies remain on its own branch.

## Deliverables

- [Progress Engine design](PROGRESS_ENGINE_DESIGN.md)
- [Transaction and idempotency contract](TRANSACTION_AND_IDEMPOTENCY_CONTRACT.md)
- [Policy decision checkpoint](POLICY_DECISION_CHECKPOINT.md)
- [Event projection matrix](EVENT_PROJECTION_MATRIX.md)
- [Security and concurrency report](SECURITY_AND_CONCURRENCY_REPORT.md)
- [Replay and recovery report](REPLAY_AND_RECOVERY_REPORT.md)
- [Requirements traceability](P03_REQUIREMENTS_TRACEABILITY.md)
- [Implementation report](P03_IMPLEMENTATION_REPORT.md)
- [Versioned batch response schema](schemas/v1/batch-response.schema.json)
- [Additive Progress Engine migration](../../../supabase/migrations/20261129092921_p03_progress_engine.sql)
- [Isolated P03 Compose overlay](../../../supabase/p03/compose.yaml)
- [Verified replay SQL](../../../supabase/p03/replay.sql)
- [Synthetic Auth grants](../../../supabase/tests/p03_auth_grants.sql)
- [Synthetic data and API grants](../../../supabase/tests/p03_fixtures.sql)
- [HTTP, transaction, concurrency and security checks](../../../supabase/tests/p03_http.py)
- [Reproducible isolated runner](../../../supabase/tests/run-p03.sh)

P01 event, stored envelope and successful event receipt formats are preserved. The new response schema wraps ordered v1 event receipts in a batch result. P03 adds an installation-local write role, forced-RLS policies, exact synthetic authorization, canonical ledger append, per-owner revision lock, projectors, bounded session lookup and clone replay. Eleven event types are available under the synthetic policy. Five are disabled, including assessment, error retest, standing consent changes, legacy import and correction.

## Reproduce the checks

Run with local Docker and Compose, Python with `jsonschema` and `referencing`, and the existing pinned images. The runner creates random loopback ports and credentials and tears down both installations. Use the following commands from the repository root.

| Command | Result |
| --- | --- |
| `bash supabase/tests/run-p03.sh` | Exit 0. 80 named local checks. Two replay transactions committed with matching counts and hashes for 14 relations. |
| `bash supabase/tests/run-p01.sh` | Exit 0. 45 PostgreSQL assertions, 16 event types, 28 negative contract cases and successful envelope/receipt validation. |
| `bash supabase/tests/run-p02.sh --codex` | Exit 0. 70 PostgreSQL assertions and 95 named checks. Authenticated local Codex discovery, profile, receipt and ownership/administrative denials passed. |
| `bash supabase/p02-1/pilot.sh` with `start`, `status`, `restart-gateway`, `test-upstream-outage`, `diagnose`, `down` | Exit 0. 44 named checks across startup, restart, diagnostics and outage recovery. |
| `bash supabase/p02-1/p02-1b/run.sh` | Exit 0. 111 named checks, including two isolated installations, exact resource and token checks and actual restricted OAuth reads. |
| `npx --offline --yes supabase@3.4.0 --version`, `migration new --help`, `db advisors --help`, `migration list --help` | Exit 0. Created the migration with `migration new p03_progress_engine` against the repository. Applied the migrations with psql inside the isolated Compose stack. |
| `ruff check supabase/tests/p03_http.py`, `bash -n supabase/tests/run-p03.sh` | Exit 0. |
| `gitleaks dir --redact=100 --no-banner` on the 16 P03 files and on the P03 runner output | Exit 0 on both scans using Gitleaks 8.30.1. Zero detected secrets. |

Before implementation the ordinary P01, P02 and P02.1B runner logs showed passing local regressions. There was no recorded baseline suite failure. The earlier sandbox denied direct access to the Docker socket. P03 development runs separately identified a reserved SQL argument name, missing fixture-owner/Auth grants, a synthetic scheduling fixture collision, SQL denial wording, background sessions blocking template-clone creation, and an ambiguous SQL alias in the replay script. The P03 runner uses consistent dump/restore for replay. Advisor command syntax was verified. No CLI-managed or hosted advisor target was run.

## Gate disposition

| Gate | Evidence |
| --- | --- |
| A Transactions | Atomic commits and failures, exact retries and stable receipts verified locally. |
| B Concurrency | Real competing REST transactions on PostgreSQL and independent owners verified locally. |
| C Authorization | Verified locally for the restricted synthetic runtime. Actual learner consent remains policy blocked. |
| D Learning integrity | Synthetic mandatory projections verified. Production lexical identity, error grouping, grading and consent remain policy blocked. |
| E Replay | Verified locally. Replayed 318 canonical events in 36 batches for two owners. Both rebuilds matched counts and hashes for all 14 checked relations. Mismatched projections and missing sequence were refused. SRS and import replay are deferred. |
| F Regression | P01, P02, P02.1 and P02.1B local paths remained operational. |

Keep the owner decisions in the [checkpoint](POLICY_DECISION_CHECKPOINT.md) open. P04 needs an approved schedule and assessment reducer, with D03/D04 behavior and the scheduling part of D05 decided. P07 retains legacy import. Hosted OAuth conformance, distributed authorization state, hosted writes and actual cross-client synchronization stay open. AC-15 remains unsatisfied. `P02_1B_BLOCKED` and `S1_BLOCKED` remain active.

On the final P03 run, 20 serial 10-event HTTP batches measured p50 108.5 ms, p95 141.0 ms and maximum 163.5 ms, excluding operator fixture approval. One 100-event batch measured 568.5 ms. The contended owner lock returned a retryable response in 758.2 ms with a 750 ms lock budget. These are one-run loopback observations on PostgreSQL 17.6, GoTrue 2.199.0, PostgREST 14.18, Docker 29.8.0 and Compose 5.5.1. AC-11 remains open.

P03 changes are left for review in the working tree. The canonical corpus, active Tutor and hosted deployments were untouched.
