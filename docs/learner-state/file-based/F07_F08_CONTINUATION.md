# F07/F08 continuation — synthetic qualification evidence

Date: 2026-12-03 ICT. No production reads/writes or cutover. Runtime 0dc6275e4621e56d798356e7d0d4244967efe875. State 5df304f474bfd787c1e5bd5a3f1e17d665fc40ab (revision 4, sequence 10). Content dd063a444871fd3c67b253fbd9f543a77672e76e.

## R02 / R05 / Project recovery

- New synthetic read-only owner request [#14](https://github.com/khanhpn308/ielts-file-integration-synthetic/issues/14), approved payload digest 6ff2376e09dd5794dd15a0c7fbf719e2173524a40b929411b0268b7c01707619, full canonical envelope digest 70679def85fe9faf7acc071cd3e681720ef87d62baaaa386df132348d7249beb. Deterministic SHA-256 computed in Python.
- Owner retry comment 7353255567 was sent after no active/terminal result was found. One branch ielts-request/14/70679def85fe9faf7acc071cd3e681720ef87d62baaaa386df132348d7249beb/1 was created at the pinned runtime after again checking comments and recent runs. Actual ChatGPT Project connector performed the actions. Branch run 46933121614 SUCCESS; job 143647359402. Bot running comment 7353269761, terminal comment 7353270342: READ_ONLY/VERIFIED, bound to issue 14 and full envelope; elapsed worker 4.244s. No new learning observation, session or save.
- Delayed primary issues run 46933139441, job 143647373534, emitted {"issue_number":13,"status":"READ_ONLY","transport_status":"TERMINAL_REPLAY_SKIPPED"}. This is actual cross-trigger replay suppression for Issue 13, not Issue 14 and not proof of overlap. Prior branch run 46932073886 completed earlier. R05 real CAS conflict acceptance remains run 46932715243 (two hosted concurrent GraphQL writers, isolated fixture).
- No issue_comment workflow was listed by event-filtered API after the new retry. R02 hosted event delivery and simultaneous different-event workflow overlap are OPEN. Do not send further retries to verified Issues 13 or 14; absence of a run does not prove a specific provider failure. No fabricated event or changed request body.
- Scope: Project read-only recovery PASS. New write recovery is not qualified by this test.

## F07 evidence ledger

| Gate | Evidence | Disposition |
| --- | --- | --- |
| Actual owner Project connector | Issue 14 and verified branch worker above | PASS read-only |
| Metadata lock and save | Prior Project Issue 9 lock, Issue 10 failed validation, corrected Issue 11 save; issue 11 terminal receipt read again | PASS for observed corrected save, preserve negative result |
| Authoritative save and cross-chat resume | Current Project independently retrieved manifest, active-session, checkpoint, overview and last receipt at state SHA 5df304f; receipt path commit-history API independently returned 5df304f; checkpoint SHA-256 equals receipt checkpoint_digest cf79e57b0444ee4ce0989b2a1e92f7eb49e5c313174493e3e3971cb7c9b20c6e | PASS for this saved session |
| Receipt binding | save 13e2cd45-39a6-45da-98e5-fa74d7b6e4ff, session 33b83f51-69cc-48a8-9744-6ffe0c9faae4, revision 4, sequence 10, 5 introductions, lock null | PASS |
| Scoped due and errors | Pinned manifest by_due_date exact page contains 8 distinct rows due 2026-12-03; Issue 14 returned one scoped error | PASS bounded reads; full ranked pagination not re-executed here |
| Read-only preservation | Before/after main, learning-state and learning-content refs identical | PASS |
| Direct unchanged sync | Prior R01 Project acceptance in TRANSPORT_RECOVERY.md | Prior PASS |
| Reading isolation | Prior Project partial Q1–4 trial reported no answer-key read and no saved result; exact before/after tool trace unavailable, full submission retest not done | PARTIAL |
| Integrated context metrics | Four direct state documents (manifest, active session, checkpoint, overview), receipt and one due index page read; file content character lengths 4939, 16, 291, 1134, receipt and page independently verified. Not full connector response bytes or tokens. | PARTIAL |
| New write fallback, per-answer no-storage full trace, permission-loss and actual 00:15 scheduled run | Not exercised in this turn | OPEN |

Prior Project history is supporting evidence only when no tool trace is available. Do not declare FILE_CHATGPT_WEB_E2E_PASS or all BR rows complete from partial acceptance. A new tracked save requires actual fictional exercise evidence, exact frozen summary and explicit approval, never manufacture a learner authorization.

## F08 benchmark

Workflow [46933173521](https://github.com/khanhpn308/ielts-file-integration-synthetic/actions/runs/46933173521) SUCCESS, both matrix jobs emitted F08_HOSTED_RUNNER_BENCHMARK_PASS. Test commit 5e49452d2646911dc31774851e0b83b21c7b0e08, isolated qualification/f08-scale-20261203 branch, ubuntu-24.04 Python 3.12, read-only contents permission. Existing benchmark uses in-memory synthetic projections, bounded indexes, realistic serialized evidence, incremental save and maintenance; not a real target-size GitHub remote save or complete history replay.

| Metric | Design (job 143647508915) | Stress (job 143647509110) |
| --- | ---: | ---: |
| Vocabulary / collocations | 5000 / 25000 | 10000 / 50000 |
| Review rows / errors / sessions | 100000 / 10000 / 1500 | 500000 / 50000 / 5000 |
| Index pages/files | 2450 | 6285 |
| Derived bytes | 94925532 | 289687086 |
| Ledger bytes | 124073290 | 620810890 |
| Max page bytes (cap 131072) | 131063 | 131045 |
| Rebuild ms | 5832.518 | 21664.973 |
| Exact cold p50/p95 ms | 3.943 / 4.205 | 3.049 / 3.367 |
| Due cold p50/p95 ms | 231.914 / 278.936 | 864.262 / 926.238 |
| Due warm p50/p95 ms | 92.669 / 93.815 | 326.564 / 336.646 |
| Due reads / bytes | 54 / 6235964 | 110 / 12793903 |
| Incremental save ms / changed files / bytes | 62.280 / 62 / 1090518 | 68.218 / 74 / 1374580 |
| Maintenance ms / changed files / bytes | 176.795 / 92 / 3526601 | 179.892 / 125 / 4392604 |
| Peak RSS kB | 404340 | 1289900 |

Keep full results in workflow logs and earlier SCALE_RESULTS.json. Five due trials per configuration; descriptive p95 only. Real queue latency is separate: Issue 14 created 17:23:24Z, branch run created 17:23:52Z (28s); branch worker terminal log 17:24:20.416Z (56s from issue, includes deliberate retry and scheduling). Do not equate local runner times with actual user-visible time.

### Trade-offs and provisional recommendation

File-based storage: portable private Git repo, immutable source and receipt commits, no persistent personal server; costs are GitHub event/runner delay, repository growth, multi-page due scans, and dependence on connector permission and event delivery. Supabase/Render candidate: indexed relational queries and transactional persistence, potentially lower bounded query cost; requires hosted service, database/RLS/auth and operational maintenance. No equivalent current database benchmark has been run here; do not claim either is faster from incomparable data. Keep existing canonical store unchanged; 500 rows/page remains provisional. Optimize due-page transfer only if measured target workload violates an owner-approved latency budget.

### Cutover and rollback plan (design, not executed)

1. Finish F07 traces, R02/overlap qualification or obtain explicit owner waiver with documented impact, target-size end-to-end publish/readback and F06 import parity. Resolve all mandatory BR gates; record evidence and limitations. No production change before owner chooses canonical store.
2. Obtain separate authorization for a read-only export of the existing canonical DB. Pin schema/policy and capture encrypted private backup, export manifest, source/event/receipt IDs and high-water revision. Exclude secrets from repo; inventory and test restore in isolated fixture.
3. Dry-run import to a private isolated candidate; verify exact membership, counters, per-key histories, due, analytics, receipt/ID preservation and intentional policy divergences. Compare equivalent DB and candidate requests and collect real connector bytes, latency and errors. No dual canonical writer.
4. At owner-approved maintenance window, freeze new writes and reconcile active/pending sessions and latest verified receipts; verify final delta and backups. Switch one canonical writer only after parity and permission checks. Keep previous store read-only and restorable.
5. Smoke test tracked start/save with explicit payload consent, receipt/publication readback, separate-chat recovery, due, read-only sync, least privilege and no duplicate observations; monitor verified latency/queue failures. If any mandatory check fails, stop candidate writes, reconcile receipts and any committed delta into previous store with approved idempotent import, validate parity, then switch back. Never force-reset authoritative branch or silently lose post-cutover writes. If reconciliation cannot be proven, keep both stores read-only pending owner decision.
6. Do not remove old DB, Render or backups automatically. Explicit owner acceptance after retention window and verified restore is required.

F08 benchmark and planning deliverables advanced; final qualification still PARTIAL because hosted design-size publish/replay, equivalent DB baseline, production permission/schedule and remaining F07/BR gates lack evidence. No canonical store decision, migration, or production write performed.
