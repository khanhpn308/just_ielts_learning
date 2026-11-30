# P06.5 implementation report

## Baseline

P06.5 branches from `948607412498d5336e80d997961287f2a9d61487`, the checked-out and remote `feat/v2-learner-state-p06-4` tip of `khanhpn308/just_ielts_learning`. The P05 checkpoint `59fa5948920dac855f25ff163de3a337e524074b` and main `185a986e9e32a0f418fba2cec89d9c809d511f5a` are ancestors. S1 is a preserved side branch at `6bd75ca0be0f398f164dc611db8d19880ce507e4`. The P00 archive matched SHA-256 `35602aa739c954b506ec084ab01b68735d8a4f51bd6c00c3863d5ac618270b0e`. All 16 P03 artifact hashes matched the policy freeze manifest.

## Historical acceptance gates (pre-R3; superseded for current disposition)

The following original implementation report uses its own gate grouping and records prior local evidence. It is retained for provenance, not treated as a current R3 verdict. See the R3 report for the original A–G acceptance mapping and current blockers.

| Gate | Disposition |
| --- | --- |
| A. Durable registration & chunk atomicity | **Verified locally**: `manifests` and `progress` bind grant UUID, initial checkpoint, chunk order, and per-chunk receipt digests; each chunk couples canonical batch, events, P03/P04 projections, P06.3 bridge, owner revision, and deferred constraints in one transaction (`Atomicity`, invalid-second-event, projector fault, and deferred constraint tests). |
| B. Chunk order, bounds & uncertain-commit recovery | **Verified locally**: predecessor verification, contiguous policy/cardinality/byte splitting within 100-event/256 KiB/130-event bounds, backend-crash rollback, lost-response recovery via separate verified `read` and exact `receipt` lookup, and corrupted predecessor digest rejection (`Uncertain commit`, `Order and limits`). |
| C. Owner lock, scope, consent & security boundaries | **Verified locally**: owner profile lock serializes execution, consent updates, `stop`, `activity`, `observe`, and attestations; Auth session, installation/resource/client scope, expiry, revocation, consent version, exact digests, historical RPC blocking, and unprivileged DDL/table access denials are enforced (`Consent and concurrency`, `Security`). |
| D. Fail-closed capture, activity fence & restart recovery | **Verified locally**: `activity` establishes a durable fence on outstanding `session_end` manifests under the owner lock before presenting or accepting new learning activity (failing closed with `ACTIVITY_NOT_DURABLE` when unavailable); `observe` failure or response loss rejects capture advance (`CAPTURE_NOT_DURABLE`), separates `DENIED`/`NOT_SAVED` rejections from pending/uncertain retries with preserved identity/clock, and blocks the prior `session_end` manifest across restarts (`ACTIVITY_RECONCILIATION_REQUIRED` / `REQUIRED_EVIDENCE_PENDING`) even with zero `observed` rows. |
| E. Conflict, reconciliation & end-without-save | **Verified locally**: concurrent/revision/checkpoint/identity conflicts freeze the suffix as `CONFLICT` while keeping committed prefixes intact; explicit `reconcile` retires the suffix, clears its active fences, and links replacement manifests; `stop` revokes prior grants, clears active fences, and reconciles visible receipts (`Recovery and closure`). |
| F. Final closure, learning integrity & completion report | **Verified locally**: `CLOSED_VERIFIED` requires an authorized `session_end` manifest, ordered verified predecessors, matching current checkpoint, zero unresolved `observed` or `attestations` rows, zero open `activity_fences`, verified read-back, real P06.3/P04 same-day reduction, standing provenance, and bounded privacy-preserving completion reporting (`Learning integrity`, `Recovery and closure`). |
| G. Clone replay, privacy & predecessor compatibility | **Verified locally**: two isolated clone dump/restore replays match across 16 canonical relations and all `ielts_p063_private`/`ielts_p064_private`/`ielts_p065_private`/`ielts_p04_private` operational hashes after the R2 migration/gateway updates; service logs omit credentials, tokens, and private canaries; predecessor P01–P06.4 and integrated P03–P05 suites passed against checkpoint `5fb231c` (`run-p06-5.sh` rerun post-remediation; AC-11 scale and AC-15 hosted/cross-client proofs remain open). |

## Inventory

| Path | Purpose |
| --- | --- |
| `docs/learner-state/p06/p06-5/` | Architecture, execution, recovery, closure, tests, reporting and this checkpoint. |
| `supabase/migrations/20261130034706_p06_5_durable_submission.sql` | Additive, disabled-by-default manifest state, owner-scoped execution and receipt verification. |
| `tutor/p06-5/submission.py` | Trusted local confirmation, serial execution, restart and no-save reconciliation. |
| `supabase/p06-5/auth-lab.sql` | Disposable GoTrue-session read grants. |
| `supabase/p06-5/replay.sql`, `supabase/p06-5/operational-manifest.sql` | Clone reconstruction and operational integrity comparison. |
| `supabase/tests/run-p06-5.sh`, `supabase/tests/p06_5_submission.py` | Repeatable restricted runtime and failure injection. |

## Release dependencies

P06.6 must qualify native confirmation and evidence provenance, cross-client assessment visibility, recovery on genuine client restart, current hosted resource and client binding, revocation and safe traces. Hosted execution and production writes stay disabled. The local lifecycle projector uses the approved synthetic policy. For a stale attested revision, the original observation remains pending until a reviewed evidence and authorization contract can qualify a revised event. P07 owns backup completeness, storage overhead and retention. `P02_1B_BLOCKED`, `S1_BLOCKED`, `WAIT_FOR_UPSTREAM`, AC-11 and AC-15 remain open.

[Transaction evidence and commands](TRANSACTION_SECURITY_AND_FAILURE_TEST_REPORT.md) · [Closure and reconciliation](CONFLICT_AND_CLOSURE_INVARIANTS.md) · [P06.4 requirements](../p06-4/MIXED_POLICY_SUBMISSION_MANIFEST.md#p065-execution-requirements)

## Current R3 checkpoint

R3 implementation is `c71aed1ab9731ba5dbbce919eee270ea88bdbd38`, descended from R2 `a03043248de3073c981e0fd3fc97d06497514f4d`. The scoped diff is six implementation/test artifacts (2513 insertions, 24 deletions). CI integration has not changed the learning core. R3 replaces manifest-dependent coordination and bare-UUID retirement with session activity tracking and qualified decisions. Current disposition: **P06_5_LOCAL_ACCEPTED** for the tested synthetic release. U1 was reproduced and corrected by the additive migration. P06.6 adapter development may use this baseline; hosted and production activation remain disabled.

[R3 implementation, evidence, open findings and original A–G traceability](R3_SESSION_ACTIVITY_AND_RECONCILIATION_REPORT.md).


## Final release validation — 2026-11-30

**Tested implementation checkpoint:** `2ec26f19f5297213c452b60c5e44f01cf763afe5` (R3 + additive U1 correction). Both push-triggered runs and their jobs completed successfully on the exact SHA and profile-specific dispatch branches. Verified bounded job-log summaries and artifact metadata:

| Profile / suite | Run | Job | Artifact | Exit | PASS markers | Seconds |
| --- | --- | --- | --- | ---: | ---: | ---: |
| r3-u1-release-open | [46404042813](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46404042813) | 141797609510 | 15370793524 | 0 | 12 | 30 |
| r3-u1-release-closed | 46404042813 | 141797609510 | 15370793524 | 0 | 9 | 14 |
| r3-runtime-replay-upgrade | 46404042813 | 141797609510 | 15370793524 | 0 | 98 | 136 |
| r3-final-integrity | [46404047230](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46404047230) | 141797624150 | 15370218319 | 0 | 4 | 3 |

Both summaries end in profile_result=PASS. The release runner executes the tested U1 open/closed fixtures with the actual additive migration, the P06.5 submission and 11A–G challenge entry points, two deterministic replay passes on one isolated restored clone, and an isolated historical upgrade fixture. Its assertions cover ledger and projection atomicity, explicit consent, ordering, exact receipts, activity lifecycle and restart, closure, and synthetic privacy canaries. The integrity runner checks protected paths relative to R3, Python and shell syntax, diff whitespace, scoped Ruff lint, and scoped Gitleaks scanning. These are scoped checks, not proof of absence of all defects or secrets. Artifacts are retained for three days; the bounded summary above is the durable record. Artifact contents were not independently downloaded.

**U1 disposition:** fixed and verified for the reproduced legacy reconciliation scenario. The migration restores unqualified deferrals to pending state, preserves history and bumps revisions; it is idempotent and refuses ambiguous already-closed history rather than fabricating authority or changing canonical closure. Replay checks qualified deferral linkage. An ambiguous closed-history installation still requires operator review before migration; this is a deliberate fail-closed maintenance condition. Other historical observation/fence combinations are not exhaustively tested.

**Evidence scope:** predecessor history and P06.2–P06.4 regression evidence is from the exact earlier R3 CI checkpoints. The release diff changes no predecessor source, R3 gateway, canonical corpus, or earlier migration; it adds a data-only U1 correction and replay/runner changes. Reuse earlier evidence within that scope; do not claim that every predecessor suite was rerun with U1. The original R3 mutation evidence remains applicable to the unchanged R3 function bodies; M3 remains masked in the ordinary activity scenario and is detected only under the tested privileged synthetic fault. No deployment or production database writes occurred. Main remains at 185a986e9e32a0f418fba2cec89d9c809d511f5a; the original R3 feature ref remains at c71aed1ab9731ba5dbbce919eee270ea88bdbd38.

**Decision:** P06.5 local/synthetic implementation acceptance PASS for the defined and exercised A–G gates, with explicitly bounded evidence. Not a P09 independent audit, not approval for hosted or production execution, not final AC-11/AC-15 acceptance. P06.6 development may use the tested release checkpoint as its baseline; actual client adapters, cross-client receipts and native confirmation, operational response bounds, P07 backup/restore and installation-specific upgrade review, P08 hosted proof and P09 audit remain separate. Do not merge into main or activate production without the separately required owner decision.

## Current A–G acceptance (local/synthetic scope)

| Gate | Result | Commit-bound evidence |
| --- | --- | --- |
| A — Atomic exact authorized batch | PASS | Run #10, submission faults_and_srs: invalid second event, projector and deferred constraint rollback; backend crash rollback in mixed_and_recovery. |
| B — Ordered durable multi-batch manifest | PASS | Run #10, mixed_and_recovery, large_manifest, byte_manifest: policy splits, ordered predecessors, exact chunks, receipt verification and size ceilings. |
| C — Retry/restart no duplicate SRS/observations | PASS | Run #10, mixed_and_recovery, faults_and_srs, unsupported, 11A/B/E/G; exact retries and lost response recovery, same-day SRS behavior. |
| D — Concurrent writers/revocation fail safely | PASS | Run #10, competing_and_stop, 11C/D, restricted SQL denials; earlier consent regression #2 and M1/M2 controls #5. |
| E — Final closure only with verified predecessors | PASS | Run #10, receipt corruption rejection, activity lifecycle and closure challenges, U1 open/closed upgrade; #5 M1, #6 scoped M3 fault evidence. |
| F — Authoritative completion reports | PASS | Run #10, distinct authenticated read-back, missing read-back not success, exact receipt recovery, manual/pause/closure and no-save checks. |
| G — Historical transaction/replay compatibility | PASS (scoped) | Run #10, two identical canonical/operational replay comparisons and upgrade tests; #1 integrated history and #2 predecessor regression on R3; #11 scoped integrity. |

All statuses refer to the implemented local/synthetic work package and cited scenarios. Earlier evidence ledger entries remain historical; this decision supersedes earlier pending labels.
