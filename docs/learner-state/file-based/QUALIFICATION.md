# File-based PoC and cutover gates

Status: business requirements frozen BR-001–147, implementation unqualified. No real learner migration or deployment performed. Preserve current qualified Supabase runtime and ongoing session-based branch. Use synthetic private fixtures and isolated test repos; no synthetic writes to real learner account.

| Phase | Deliverable and acceptance |
| --- | --- |
| F01 | Final JSON Schemas, Markdown templates, canonical serialization/identity and directory contracts; valid/invalid fixtures |
| F02 | Portable deterministic SRS reducer; test all frozen lexical/grammar/error/decay rules; old P04 cases only where unchanged; replay versioned policy |
| F03 | Analytics reducer; test frozen analytics, unknowns, period clipping, distinct counts, assessment vs decay lapse; old P05 where applicable |
| F04 | Hierarchical ID directory, secondary index builder, bounded retrieval rules and reader; exact lookup, due queue, multi-filter, history |
| F05 | Atomic save builder/validator; incremental vs full rebuild parity; dedup, altered retry, stale HEAD, concurrent saves, interrupted publication, privacy, malformed/unsupported data; no partial authoritative publication |
| F06 | Historical import baseline parity on isolated equivalent fixtures, explicitly document intentional new-policy divergence; authorized read-only export baseline/parity only after approval; compare per-key state/history, counters, due queues, analytics, source/event IDs and receipts |
| F07 | ChatGPT Web practical qualification: actual connector read, deterministic execution, authorized multi-file commit + HEAD check, readback and separate-chat recovery; no laptop requirement; mandatory bounded initial read and metadata lock, no per-answer storage calls, single-session cross-chat recovery |
| F08 | Benchmarks, trade-off report, rollback/cutover plan; owner chooses canonical store only after evidence |

## Benchmark matrix
Use two independently variable axes: lexical capacity and historical data capacity. All counts below are synthetic benchmark targets, not learning goals or fixed limits.

| Domain | Design target | Diagnostic stress |
| --- | ---: | ---: |
| Vocabulary (unique) | 5,000 | 10,000 |
| Collocations (unique) | 25,000 | 50,000 |
| Combined lexical identities | 30,000 | 60,000 |
| Review history (all eligible lexical kinds combined) | 100,000 | 500,000 |
| Error occurrences | 10,000 | 50,000 |
| Sessions | 1,500 | 5,000 |

Run small correctness fixtures first (100 and 1,000 vocabulary items), then target workloads; vary history independently while holding lexical count fixed, and vary lexical count with bounded history. Include realistic and skewed topics/dates, overdue months, large error groups, personal explanations, corrections, example/attempt evidence, SRS state, immutable observation logs, session Markdown, receipts and derived index/analytics overhead. Measure their actual serialized bytes rather than summing conceptual counts as if each were an independent stored record. Maintain coherent synthetic links, dates, outcomes and eligibility; generic corpus references are not learned memberships. Stress scenarios characterize headroom and bottlenecks; report failures/limits transparently without requiring commercial-scale optimization. Target-size correctness and practical ChatGPT Web access remain required. Candidate shard sizing 100/250/500/1000 records (byte caps and tool limits enforced). Test cold/warm exact ID, expression ambiguity, due-10 including overdue months, topic+level, progress overview, weekly/monthly history, mixed session save (20 encounters + 10 assessments + 5 errors illustrative), index rebuild, conflict/retry. Record actual tool calls, bytes fetched, context tokens where measured, p50/p95 latency across repeated runs, storage footprint, changed files/bytes, validation time. Report environment and missing metrics, never invent throughput. No global scan for ordinary ID/due/overview query. Include actual connector truncation and failure behavior; compare with current intent-driven DB baseline using equivalent data/requests, not old per-question workflow. Numeric latency budgets set after measured baseline, not guessed.

## Mandatory correctness
Exact ID and normalized key lookup preserve senses and kind; no missing/duplicate records after split. Every due item including overdue found exactly once, deterministic BR-146 priority order and tie-break, continuation pinned. SRS matches frozen policy (initial, early/due, same day, failure/assistance, mastery, grammar/error, decay/catchup/BR-141, late/retry, timezone count membership, unscheduled). Analytics exact where supported, unknown stays unknown; no bucket distinct summation; incremental rebuild normalized parity. Reject stale HEAD/changed retry, no-save/empty no learning-result publication, atomic ref publication only after validation. No real data leaks to knowledge repo. Existing learner records/receipts preserved across migration; no simultaneous canonical dual writes. Verify daily maintenance at 00:15, missed-run catchup and concurrent save CAS, no scheduled upstream check/sync, private installation bootstrap, protected paths and untrusted workflow rejection. Trace all 147 BRs; execute initial SRS_TEST_CASES vectors and expand into exhaustive executable fixtures.

## Acceptance markers
FILE_CONTRACT_QUALIFIED; FILE_SRS_PARITY_PASS; FILE_ANALYTICS_PARITY_PASS; FILE_INDEX_RETRIEVAL_PASS; FILE_ATOMIC_SAVE_PASS; FILE_CHATGPT_WEB_E2E_PASS; FILE_STORAGE_SCALE_BENCHMARK_COMPLETE.
Final candidate gate: FILE_BASED_LEARNER_STATE_QUALIFIED (not yet achieved). Production cutover is a separate owner decision. Preserve existing database until approved, verified migration and rollback plan; do not delete it merely because PoC passes.

## Next action
F01 finalize machine-readable contracts and executable fixtures using frozen file policy; then F02/F03 reducers in isolated test harness. Do not restart corpus normalization or rewrite teaching harness. No Supabase migration, Render deployment or active harness switch in this documentation task.
