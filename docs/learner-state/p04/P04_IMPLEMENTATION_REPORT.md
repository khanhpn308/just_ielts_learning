# P04 implementation report

## Baseline and scope

Branch `feat/v2-learner-state-p04` starts at `b4ee7c3ba406b56a2decb3ec690a8baedd211155` on `feat/v2-learner-state-p03`. Verified origin at `https://github.com/khanhpn308/just_ielts_learning.git` and checked local and remote tips for the parent, main `185a986e9e32a0f418fba2cec89d9c809d511f5a`, and S1 `6bd75ca0be0f398f164dc611db8d19880ce507e4`. Verified P02.1B `484b433da7573a48b4d7cac3bb276549fc2a66d2` and P03 `b043d2614e4cb5f6beccc5a58e93ff3cd163cd5a` ancestry. S1 is outside the P04 ancestry. The 16 P03 evidence hashes match the freeze manifest. The preserved P00 ZIP SHA-256 is `35602aa739c954b506ec084ab01b68735d8a4f51bd6c00c3863d5ac618270b0e`.

Implemented local policy `learning-policy-v1` and reducer `p04-srs-v1` for approved synthetic vocabulary. The migration keeps `p03-synthetic-v1`, the 11 P03 event types and historical receipts. It adds scheduled vocabulary introductions and actual assessments only through the separate P04 evidence gate. P03's unscheduled path remains available. P04 re-encounters preserve first membership and previously assessed state. Error retests, consent change events, legacy imports and corrections remain disabled.

## Inventory

- [SRS reducer design](SRS_REDUCER_DESIGN.md)
- [Policy and lexical conformance](POLICY_AND_LEXICAL_CONFORMANCE.md)
- [SRS transition test report](SRS_TRANSITION_TEST_REPORT.md)
- [Transaction, security and replay report](TRANSACTION_SECURITY_AND_REPLAY_REPORT.md)
- [Requirements traceability](P04_REQUIREMENTS_TRACEABILITY.md)
- [P04 implementation report](P04_IMPLEMENTATION_REPORT.md)
- [Batch response schema v2](schemas/v2/batch-response.schema.json)
- [Additive migration](../../../supabase/migrations/20261129111842_p04_srs.sql)
- [Pinned operator normalizer](../../../supabase/p04/lexical.py)
- [R01–R27 machine fixtures](../../../supabase/p04/acceptance.json)
- [Version-aware replay](../../../supabase/p04/replay.sql)
- [Authenticated runtime tests](../../../supabase/tests/p04_http.py)
- [Isolated runner](../../../supabase/tests/run-p04.sh)

## Environment and commands

The P04 runtime uses the P03 loopback-only Compose overlay with PostgreSQL 17.6, GoTrue 2.199.0 and PostgREST 14.18. Docker reports 29.8.0 and Compose 5.5.1. Use CPython 3.12 with Unicode data 15.0.0 and the existing `jsonschema` and `referencing` packages. This run used CPython 3.12.3. Supabase CLI 3.4.0 command help was checked for migration creation and advisor usage. The CLI created the migration with `npx --yes supabase migration new p04_srs`. The disposable runner applies migrations through psql. Database catalog and query-plan checks run within the isolated Compose stack.

Reviewed the Supabase changelog, Data API grants, migration workflow, and PostgreSQL transaction, date arithmetic, function and RLS semantics. [Supabase changelog](https://supabase.com/changelog.md) · [Migrations](https://supabase.com/docs/guides/deployment/database-migrations) · [PostgreSQL date operations](https://www.postgresql.org/docs/17/functions-datetime.html) · [PostgreSQL transactions](https://www.postgresql.org/docs/17/tutorial-transactions.html)

## Implementation run commands

| Command | Result |
| --- | --- |
| `bash supabase/tests/run-p01.sh` | Exit 0. 45 PostgreSQL assertions, 16 event types, 28 negative JSON Schema cases and committed envelope and receipt validation. |
| `bash supabase/tests/run-p02.sh --codex` | Exit 0. Existing PostgreSQL and restricted Codex read/denial checks passed. The run logged 95 named runtime checks. |
| `bash supabase/p02-1/pilot.sh start`, `status`, `restart-gateway`, `test-upstream-outage`, `diagnose`, `down` | Exit 0. 44 named checks across the local pilot lifecycle. |
| `bash supabase/p02-1/p02-1b/run.sh` | Exit 0. 111 named local OAuth and independent-installation checks. |
| `bash supabase/tests/run-p03.sh` | Exit 0 on the historical migration set. 80 named assertions and two matching 14-relation replays. |
| `bash supabase/tests/run-p04.sh` | Exit 0. 179 named checks, all 27 vectors, and two matching 16-relation clone reconstructions. The P03 HTTP suite also passed on the P04 migration set. |
| `gitleaks dir <scoped P04 artifact copy> --redact=100 --no-banner` and `gitleaks stdin --redact=100 --no-banner < /tmp/ielts-p04-complete.log` | Exit 0 on both scopes. Runtime canary checks also passed. |
| `ruff check supabase/p04/lexical.py supabase/tests/p04_http.py` | Exit 0. |
| `bash -n supabase/tests/run-p04.sh` | Exit 0. |

The executed baseline suites passed. The initial sandbox denied ordinary Docker socket access. After Full Access was enabled, the same Docker commands ran directly. Development runs exposed the owned-RPC replacement privilege and a P03 catalog count that assumes unchanged historical schemas. The migration now temporarily assumes the existing writer role for replacement, and the P04 attestation relation uses its own schema. Fixture fixes corrected a Greek casefold expectation, a reused synthetic batch ID, a legacy probe timestamp that preceded the P03 item, and a label in a direct SQL denial probe. Longer runs also reached the five-minute fixture token expiry. The runtime test now signs in again when a valid fixture token nears expiry and still tests explicit expired and revoked token denial.

## Implementation run performance observations

The run measured 67 successful single-assessment loopback HTTP submissions. Median latency was 75.01 ms, p95 was 120.78 ms, and maximum was 138.22 ms. Measurements exclude fixture provisioning, attestation and intent issuance. These are local transaction samples. AC-11 needs the acceptance workload and retrieval path.

`EXPLAIN (ANALYZE, BUFFERS)` reported the following on 78 review rows and 18 state rows.

| Query | Default plan and execution time | Index plan with sequential scans disabled |
| --- | --- | --- |
| Counted-date membership by owner, key and frozen date | Sequential scan, 0.068 ms | Index-only scan on `p04_one_count_per_day`, 0.097 ms, one heap fetch and two shared buffer hits. |
| Prior vocabulary state by owner and key | Sequential scan, 0.022 ms | Index scan on `vocabulary_state_pkey`, 0.059 ms and three shared buffer hits. |

## Acceptance gates

| Gate | Result |
| --- | --- |
| A Policy correctness | VERIFIED_LOCAL. R01–R27 passed with independent expected values and traceability to S01–S15. The calendar offset for pre-February 2027 execution is recorded in the transition report. |
| B Determinism | VERIFIED_LOCAL. Commit and replay share the immutable reducer and use frozen dates. |
| C Transactions | VERIFIED_LOCAL. Rollback, exact retries, one counted review per date and a real owner-lock race passed. |
| D Authorization | VERIFIED_LOCAL for the restricted synthetic deployment. |
| E Replay | VERIFIED_LOCAL. Two mixed-policy rebuilds matched across 16 relations, including 440 events, 157 batches, 18 scheduled states and 78 review rows. |
| F Regression | VERIFIED_LOCAL. Historical and P04-installed P03 tests passed along with the applicable P01 and P02 paths. |

## Checkpoint technical review

Reconciled the 13 artifact paths, verified all 16 P03 artifact hashes and checked the P00 archive checksum. The checkpoint preserves the implementation, fixture definitions and runner. It adds the date-translation check, fresh runtime evidence and a second clone manifest to the existing reports.

| Fresh command | Result |
| --- | --- |
| `bash supabase/tests/run-p04.sh` | Exit 0. 179 PASS records, all R01–R27, S01–S15 traceability and two identical 16-relation clone manifests. The inherited P03 HTTP regressions also passed against the P04 migration. |
| `ruff check supabase/p04/lexical.py supabase/tests/p04_http.py` and `bash -n supabase/tests/run-p04.sh` | Both exit 0. |
| `git diff --cached --check`, `gitleaks git --staged --redact=100 --no-banner` and `gitleaks stdin --redact=100 --no-banner < /tmp/ielts-p04-handoff-runtime.log` | Exit 0. Staged sources and fresh logs contain no detected secrets. Runtime logs passed synthetic credential and evidence canary checks. |

The standalone P01, P02, P02.1, P02.1B and P03 entries above are previously recorded results. The checkpoint checked their logs and preserved the P03 artifacts. The fresh runtime exercised the P03 HTTP suite under the P04 migration. No implementation changes required other regression reruns.

The fresh sample of 67 successful assessment submissions measured 61.21 ms median, 68.95 ms p95 and 85.42 ms maximum on loopback. The prior query plan measurements remain implementation-run observations. AC-11 remains open.

## Remaining work

P05 needs bounded owner-scoped retrieval and due/overdue semantics over the committed projections. The trusted production evidence issuer, source mapping outside verified vocabulary, ambiguous and legacy reconciliation, controlled timezone settings, and adapter session-end authorization remain open. P04 applies no hosted configuration or learner-data migration.

Preserve `P02_1B_BLOCKED`, `S1_BLOCKED`, and `WAIT_FOR_UPSTREAM`. AC-11 and AC-15 remain open. The historical archive, prior migrations, Tutor and canonical corpus are preserved. The P04 changes remain available for local review on the P04 branch.
