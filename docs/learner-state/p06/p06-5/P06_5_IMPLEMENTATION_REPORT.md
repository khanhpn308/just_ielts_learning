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

R3 implementation is `c71aed1ab9731ba5dbbce919eee270ea88bdbd38`, descended from R2 `a03043248de3073c981e0fd3fc97d06497514f4d`. The scoped diff is six implementation/test artifacts (2513 insertions, 24 deletions). CI integration has not changed the learning core. R3 replaces manifest-dependent coordination and bare-UUID retirement with session activity tracking and qualified decisions. Current disposition: **P06_5_BLOCKED for final acceptance review pending historical reconciliation upgrade provenance review and final integrity evidence**. M3 targeted fault evidence is verified; U1 is not yet a confirmed runtime failure or a production verdict. P06.6 and production activation remain disabled.

[R3 implementation, evidence, open findings and original A–G traceability](R3_SESSION_ACTIVITY_AND_RECONCILIATION_REPORT.md).
