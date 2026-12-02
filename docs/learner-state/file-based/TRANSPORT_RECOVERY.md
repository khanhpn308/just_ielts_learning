# Request transport recovery — synthetic qualification

2026-12-02. Development candidate only; production runtime and learner records untouched.

## Implemented

- R01: `SYNC_UPSTREAM` selects the concise direct-preview rule. An explicit learner update request permits a pinned read of the protected source metadata and upstream main ref. Equal commits return UP_TO_DATE without opening an Issue; differences require the existing bounded worker preview, not an assumed complete comparison. No background upstream checks.
- R02: owner-attributed `issue_comment: created` retry of the original Issue, with a digest-only command. Revalidate the original payload and installation; do not edit the Issue. Serialize same-Issue requests. Refuse foreign senders, changed digest, and terminal result replay.
- R03: isolated read-only request-branch trigger probe. It validates the branch's pinned runtime, original owner Issue and payload digest. It does not process a request or publish learner state. This is not an enabled fallback for learning writes.
- R04: PENDING_TRIGGER, RUNNING, FAILED, VERIFIED, UNKNOWN transport states. The worker posts a request-bound running marker and a terminal result with issue number, run ID, request digest and elapsed worker seconds. VERIFIED for a save still requires authoritative receipt verification.
- R05: per-Issue concurrency and trusted GitHub Actions bot terminal result lookup; conflicting bindings fail closed. Existing save receipt idempotency, exclusive session identity and atomic CAS publication remain authoritative. If a terminal comment is lost, the worker may run again; exactly-once execution itself is not guaranteed. Legacy terminal comments block replay. The new hosted retry route still needs acceptance.
- R06: deterministic nearest-rank latency reporting in file_learning/transport.py, with sample count and null for missing samples. Do not equate these timestamps with full user-visible latency.

## Hosted evidence

Development code commit: 2bec36d11ea4e72ad5cc0f8d40530983d573443c
Development validation run: 46927809641 (38 tests passed).

Synthetic runtime commit: f9b6eb0d00580aa99779d7579dc7ac73bef3ff9a
Synthetic validation run: 46927862287 (38 tests passed).

Read-only branch probe: run 46927891211, successful, emitted REQUEST_BRANCH_READ_ONLY_PROBE_PASS.
Probe validated existing Issue #12 only; no new sync request or learning event.
Direct read of pinned learning-content source metadata and upstream main showed equal SHA 185a986e9e32a0f418fba2cec89d9c809d511f5a.
Issue #12 already returned UP_TO_DATE from worker run 46926772839.

Verified unchanged synthetic refs:
- learning-state: 5df304f474bfd787c1e5bd5a3f1e17d665fc40ab (revision 4)
- learning-content: dd063a444871fd3c67b253fbd9f543a77672e76e

## Observed latency baseline before patch

Source: actual Issue creation, uniquely matching worker run creation in the interval, and terminal bot comment timestamps (UTC). Mixed operation types; four observations only. This measures event-to-run creation and run-created-to-result, not isolated Python computation or user-visible latency.

| Issue | Worker run | Operation outcome | Trigger seconds | Run-to-result seconds | Total seconds |
| --- | --- | --- | ---: | ---: | ---: |
| 9 | 46916867827 | LOCKED | 5 | 21 | 26 |
| 10 | 46919460064 | NOT_SAVED | 6 | 14 | 20 |
| 11 | 46922152228 | SAVED | 105 | 22 | 127 |
| 12 | 46926772839 | UP_TO_DATE | 619 | 17 | 636 |

Nearest-rank p50/p95, n=4: trigger 6/619 s; run-to-result 17/22 s; total 26/636 s. Not a statistically robust production benchmark.

## Remaining qualification

- R01: fresh Project command must demonstrate the direct read route and zero new Issue creation when unchanged. Different-commit material preview/sync still requires end-to-end qualification.
- R02/R05: actual hosted owner retry and overlapping trigger acceptance not yet executed. Local regression tests passed; no replay of an existing verified save or preview was submitted.
- R03: read-only branch trigger PASS. No write-capable branch fallback is enabled; security and concurrent write acceptance would be required before activation.
- R04: runtime rules and status functions implemented; actual Project handling of markers needs verification. Unknown is not a failed save.
- R06: baseline measured; post-change Project performance and production-scale distribution remain unmeasured.
- F07/F08 and final qualification remain open. No production cutover or migration authorized.


## Follow-up: owner-bound recovery branch and Project acceptance

- R01: the actual Project command "Cập nhật học liệu" used SY-03 and returned UP_TO_DATE at runtime f9b6eb0 with no Issue creation. The user accepted the result.
- Code commit 62b14ca8b0cf13ea8183adc19fcaf99b8103bff0; synthetic runtime 0dc6275e4621e56d798356e7d0d4244967efe875. Development CI 46931844804 and synthetic CI 46931972223: 42/42 tests.
- Recovery branch is now executable in the synthetic candidate: fresh owner-created branch at current trusted default-branch commit, exact Issue number and full canonical request digest. Gate reads only; worker checks identity, payload/installation authorization and binding. Issue, comment and branch jobs share the same per-Issue concurrency group. Terminal results suppress replay; earlier mismatched bound markers fail closed. Existing CAS and save receipt verification prevent duplicate save effects. Sync writes are excluded from automatic recovery.
- Concurrent-save regression deliberately interleaves two identical save attempts before CAS publication in a synthetic in-memory store; both receive the same receipt, sequence remains 2, and only one save commit is created. This is not proof of concurrent hosted writes.
- Actual hosted read-only recovery: Issue 13 (errors query pinned to existing synthetic state), created 2026-12-02T17:09:50Z; branch run 46932073886 created 17:09:57Z and completed successfully. RUNNING comment 17:10:20Z; READ_ONLY/VERIFIED result 17:10:22Z, worker_elapsed_seconds 3.85. Branch gate and branch_request jobs succeeded; issue request job skipped within that push workflow. The branch recovered the request before any primary issues run was visible. This is an execution-path test, not merely a trigger probe.
- Owner retry comment 7353006877 deliberately posted to Issue 13 at 17:10:34Z to exercise terminal replay suppression; no new learning request. At initial observation the retry/primary Issue workflow had not yet appeared. Treat these hosted replay tests as pending until their job logs confirm TERMINAL_REPLAY_SKIPPED.
- The synthetic learning-state HEAD remains 5df304f474bfd787c1e5bd5a3f1e17d665fc40ab; learning-content remains dd063a444871fd3c67b253fbd9f543a77672e76e. No learner events, no production cutover. The actual branch trigger can still be delayed or canceled by the provider. One bounded same-envelope recovery is supported; never assume an absent comment means no publication.
- Remaining: hosted retry/replay readback, isolated hosted write-race qualification, fresh Project recovery route qualification and remaining F07/F08 tests. No claim of fully qualified production persistence.


## 2026-12-03 follow-up: isolated real GitHub CAS acceptance

- R05: hosted GitHub GraphQL CAS race PASS. Qualification only, not merged into runtime main. Test workflow branch `qualification/r05-hosted-race-20261203`, commit `8c55c5ca696d49819960a4dd0bde3206b03d85b3`, run `46932715243`, job `143645796872`, successful log marker `R05_HOSTED_CAS_RACE_PASS`.
- First run 46932675445 stopped before scratch branch creation because runtime tree contained progress/; revised test creates an independent root commit and a dedicated scratch branch with fresh synthetic fixture installation 00000000-0000-4000-8000-000000000011. No existing learner data inherited. Two real GitHub adapter calls are synchronized immediately before GraphQL CAS. Exactly one provider stale-head conflict; both callers return identical verified receipts, one save commit, revision 2, sequence 2; replay creates no additional commit. Start commit f92b3ec00aa01eacd9ef436f719c13d0800d7d8d; authoritative publication cf36999746ebe84cbb2a9d78fdf60c4ce8fe4a89; save ID 00000000-0000-4000-8000-000000000102. Receipt and checkpoint independently read at that commit. Scratch branch `qualification/r05-state-46932715243-1` retained for evidence.
- Scope: real provider CAS and receipt idempotency, not a two-trigger GitHub Actions overlap test or full production acceptance. R02 remains CI PASS / hosted pending: comment 7353006877 is owner-attributed via chatgpt-codex-connector; no matching issue_comment run observed. No additional retry of verified Issue 13 was sent. Do not infer provider cause solely from absent workflow.
- Direct post-test checks: synthetic main 0dc6275e4621e56d798356e7d0d4244967efe875, learning-state 5df304f474bfd787c1e5bd5a3f1e17d665fc40ab (revision 4, sequence 10), learning-content dd063a444871fd3c67b253fbd9f543a77672e76e unchanged. No production access or change.
- Remaining: actual issue_comment retry/terminal replay log, overlapping trigger qualification (distinct from CAS race), fresh Project recovery route and F07/F08. No production cutover.


## 2026-12-03 follow-up: Project recovery and F08 runner scale

See [F07_F08_CONTINUATION.md](F07_F08_CONTINUATION.md) for the evidence ledger, exact benchmark values, trade-offs and conditional rollback/cutover plan. Commit 5420aa98a40ef4cd8060ec0e9e26f9c889dd12ca.
- Issue 14: actual Project connector recovery branch run 46933121614 SUCCESS; request-bound READ_ONLY/VERIFIED, worker 4.244s. No state mutation. Delayed primary Issue 13 run 46933139441 log confirms TERMINAL_REPLAY_SKIPPED. Actual cross-trigger replay suppression PASS; simultaneous distinct-event overlap remains unverified. R02 owner retry comment 7353255567 delivered, but no matching issue_comment workflow observed. Do not retry already verified requests.
- Independently verified prior Issue 11 receipt, authoritative publication commit, checkpoint digest, session closed, revision 4 and sequence 10. F07 bounded read-only recovery PASS; full Project E2E remains partial (full Reading path trace, per-answer storage trace, permission loss, scheduled run, write recovery).
- F08 hosted-runner design and stress benchmark SUCCESS in run 46933173521 (read-only synthetic projections, not hosted target-size Git publication). Documented rollback/cutover plan. F08 final qualification remains partial; no equivalent DB baseline, full target-size hosted persistence, or complete F07/F06/BR evidence.
- Protected refs unchanged: main 0dc6275e4621e56d798356e7d0d4244967efe875, learning-state 5df304f474bfd787c1e5bd5a3f1e17d665fc40ab, learning-content dd063a444871fd3c67b253fbd9f543a77672e76e. No production cutover.
