# R3 session activity and reconciliation report

## TRIGGER / status

P06.5 R3 technical acceptance review. Implementation SHA `c71aed1ab9731ba5dbbce919eee270ea88bdbd38`; R2 baseline `a03043248de3073c981e0fd3fc97d06497514f4d`. CI/test/documentation checkpoint `7e00e8b393ed1f471a64f2358991ad2ea171e9be`. Main remains protected at `185a986e9e32a0f418fba2cec89d9c809d511f5a`. No production cutover. **P06.5 local/synthetic acceptance PASS** on the final release checkpoint below; hosted/production and independent audit remain outside this verdict.

## Root cause and corrected design

R2 paired controls reproduce (1) activity begun before a manifest, followed by another client's closure preparation, failed capture and premature close on restart, and (2) bare reconciliation UUID retiring a manifest and clearing active fences, permitting a new closure without unresolved work. Root causes are manifest-dependent activity identity and unqualified disposition authority. R3 coordinates work in the exact session before presentation or acceptance, persists pending captures independently of the manifest and separates manifest retirement from activity disposition. Reference: `supabase/migrations/20261130060000_p06_5_r3_session_activity.sql` and `tutor/p06-5/submission.py`.

## Data model and transaction contract

| Record | Responsibility |
| --- | --- |
| session_states | Owner/installation/session activity and intake revisions |
| session_activities | Stable activity/action/exercise identity, scope, state, observation and disposition linkage; no raw response text |
| manifest_activity_bindings | Initial activity revision, intake revision and digest |
| activity_dispositions | Qualified action, exact proposal and confirmation, scope, affected IDs, revisions and reason |
| Existing grants, manifests, progress, observations, fences, stops | Immutable authorization and receipt provenance, historical compatibility and pending-work accounting |

Activity lifecycle: COORDINATED → PRESENTED for exercises; capture intake begins CAPTURE_PENDING and can become CAPTURE_UNCERTAIN after uncertain transport, CAPTURED after durable observation, VALIDATED or UNSUPPORTED after evidence processing, and ACCOUNTED only after verified event processing. REJECTED and QUALIFIED_DEFERRED are terminal dispositions subject to their specific authority rules. A learner can recover, retry, continue or explicitly defer applicable activity. Retry/continue preserve pending work; recover requires committed observation; validated savable evidence cannot be deferred. Stop and manifest retirement never implicitly dispose of session activity. A fresh process reads the authoritative state rather than relying on its local cache.

The owner profile row lock serializes capture, authorization, activity, consent and closure. Authorization binds the exact snapshot and registration atomically; chunk execution rechecks eligibility and receipt prefix, records all ledger/projection/progress changes atomically, and returns separate authoritative read-back. Final closure checks mode, final chunk, event identity, checkpoint, required observations, open activity, intake revision and fences. RLS and restricted roles remain in the local lab; production executor activation is not provided.

## Evidence ledger

| Evidence | Tested commit | Observation |
| --- | --- | --- |
| [History #1](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46388995265) | ac508ccb606292f9d670863d68c25ddd0131a23e | 228 integrated history PASS markers / exit 0; overall run failed later before deterministic tests |
| [Regression #2](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46390379609) | ee6b41a503a63f0997446453f42a0f0ea3a026bc | 21 unit tests, 93 MCP, 63 evidence, 59 consent markers; all exits 0; artifact 15364255071 |
| [Controls #4](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46392671158) | 3c576cc3484b8a013182cfa8d2f68c048d1e84e0 | R2 negative 9 / 39 s; R3 positive 7 / 19 s; exits 0; artifact 15365156986 |
| [Mutation #5](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46395585963) | ef2065440127bb6d07beb15c574886f1a68d0d6a | Baseline 9 / 86 s; M1 5 / 56 s; M2 6 / 58 s; M3 6 / 58 s; exits 0; artifact 15366366109 |
| [M3 fault #6](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46398493514) | 7e00e8b393ed1f471a64f2358991ad2ea171e9be | Baseline 7 / 84 s; mutant 7 / 67 s; both exits 0; artifact 15368312852 |

All CI core implementation paths are unchanged from R3. Paired controls are not mutations. M1 detects removal of the registration open-activity predicate; M2 detects removal of proposal-digest equality. M3 remained MASKED_IN_TESTED_SCENARIO_NOT_DETECTED because the earlier activity gate rejected closure. M3 fault #6 isolates a different predicate by changing the stored close_event_id and recomputing the outer manifest digest in a disposable lab; the original confirmed digest and chunk remain unchanged. Observed baseline FINAL_CLOSURE_INCOMPLETE, no close/progress; mutant commits; clean controls succeed. This is privileged fault injection, not ordinary authorized-path reachability, and not global reachability proof. Normal callers cannot edit grant documents.

The owner reported local R3 full runtime/challenges 11A–G, two deterministic isolated-clone replays and upgrade PASS. The exact runner is committed, but this report distinguishes the owner's account from directly inspected hosted CI. Predecessor integrated labs install R3 while exercising predecessor authority paths, not all enabled R3 execution.

## Historical A–G traceability (pre-release review; superseded by current decision below)

| Gate | Scope | Evidence and disposition |
| --- | --- | --- |
| A | Atomic exact authorized batch | P06.5 runner invalid second event, projector and deferred-constraint faults; owner-reported R3 full result; M1 registration rollback independently supported. Final review open. |
| B | Ordered durable multi-batch manifest | Runtime runner order, policy split, predecessor proof and prefix recovery; owner-reported local; review open. |
| C | Retry/restart no duplicate SRS/observations | Runtime exact receipt/capture retries and 11A/B/E/G; paired recovery controls verified; full local result owner-reported. |
| D | Concurrent writers/revocation fail safely | Owner-lock serialization, 11C/11D, consent regression and M2; direct CI partial support plus reported full local result. |
| E | Final closure only with verified predecessors | Paired controls, 11A/B/C/F, M1; M3 activity case masked; targeted fault detected; upgrade provenance finding open. |
| F | Authoritative completion reports | Separate read-back and exact receipts; 11E/F/G; owner-reported runtime; no hosted-client claim. |
| G | Historical transaction/replay compatibility | Integrated history #1, predecessor regression #2; owner-reported R3 clone replays and upgrade; final integrity review and historical provenance open. |

These statuses do not declare final gates passed. Do not count PASS markers as a substitute for individual assertions or verification of predecessor evidence.

## Historical finding U1 — legacy reconciliation provenance (subsequently reproduced and corrected)

R2 `request_v1` reconciliation (baseline migration lines 763–775) accepts a bare action UUID and marks fences reconciled. R3 backfill (lines 194–215) maps fence records with no observation and non-null reconciled_at to QUALIFIED_DEFERRED without establishing a new qualified decision. This path may classify unresolved historical work as excluded despite lack of learner confirmation. The existing upgrade fixture creates an unresolved fence and checks preservation; it does not exercise an already unqualified-reconciled fence. Verify in a disposable R2-to-R3 upgrade: reproduce bare reconciliation on R2 without closing, migrate, inspect open activities and disposition provenance, and challenge fresh closure. Do not repair or relabel a deployed store. A reproduced premature closure is an acceptance blocker and requires additive corrective remediation. Also verify historical observed/attested event linkage where multiple legacy fences exist. Do not infer a runtime failure from this static finding alone.

## Exact core artifact inventory (R2 → R3)

- supabase/migrations/20261130060000_p06_5_r3_session_activity.sql
- supabase/p06-5/replay.sql
- supabase/tests/p06_5_challenge.py
- supabase/tests/p06_5_submission.py
- supabase/tests/run-p06-5.sh
- tutor/p06-5/submission.py

The GitHub compare reports 2513 insertions and 24 deletions. CI and documentation changes are separately scoped. Historical migrations and canonical corpus are not rewritten.

## LIMIT / P06.6 and P07

P06.6 must prove genuine client ingress, scoped confirmation, durable coordination before content/answer release, exact restart and receipt recovery, cache/trace protections and capability gating; no direct model bypass or unverified hosted OAuth. Keep unsupported evidence and assessment types pending. Activity lists in the inspected open_activities/deferred_activities SQL are not explicitly row-bounded; evaluate response/retention bounds without silently omitting required work.

P07 must restore exact batch documents, source references, both proof formats, grants and consent, manifest/progress/receipts, pending metadata, fences, stops, session activity/revision/binding/disposition records, then verify replay and restore of operational history. Legacy fence provenance must be addressed before import/upgrade claims. Scale and retention capacity require measurement, not a promise of free storage. P02_1B_BLOCKED, S1_BLOCKED, WAIT_FOR_UPSTREAM, AC-11 and AC-15 remain open.

## Historical OUTPUT / final acceptance prerequisites (now completed within tested scope)

- U1 reproduction/disposition; M3 fault evidence has been verified.
- Final scoped lint, syntax, secret/privacy and protected historical integrity checks, plus evidence review.
- Final A–G decision with commit-bound evidence; no merge into main without owner approval.

## Verified M3 fault result

Run [46398493514](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46398493514), SHA `7e00e8b393ed1f471a64f2358991ad2ea171e9be`, completed successfully. Job logs: baseline 7 PASS markers / exit 0 / 84 s; mutant 7 PASS markers / exit 0 / 67 s. Artifact `15368312852`. Summary reports `mutation_m3_fault=DETECTED_UNDER_PRIVILEGED_SYNTHETIC_FAULT` and `profile_result=PASS`. The intact final guard rejected the corrupted close identity, the mutant committed, and the clean closure controls succeeded. The ordinary activity-first M3 result remains masked; the privileged fault proves a distinct defensive predicate, not ordinary authorization bypass. No full regression rerun.

## U1 verified reproduction and corrective candidate

Run [46399433463](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46399433463), SHA `c53e823cbb5ab16d896cb13f88abcbb6c57fa45d`, completed with exit 0, 9 PASS markers, 38 seconds, `finding_u1=REPRODUCED_NOT_ACCEPTANCE_PASS`. U1 is a confirmed acceptance blocker. The additive SQL candidate in `scripts/ci/r3-u1-candidate.sql` conservatively restores unqualified historical deferrals to pending activity, increments both activity and intake revisions, and preserves canonical history and old fences. It refuses ambiguous already-closed history and unexpected provenance before writing. Profile `r3-u1-fix` verifies open-history recovery, idempotence, genuine qualified deferral and closure, and atomic refusal of ambiguous closed history in separate synthetic labs. Candidate is not a release migration and has not yet passed execution. No production writes. The local environment lacks the Supabase CLI; generate the release migration via the CLI after candidate verification. Final acceptance remains blocked.


## Verified U1 corrective candidate result

Run [46400879838](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46400879838), SHA `d90efc1a1b23d82c2ea660a4c1cf707fa07c0a96`, exact push branch `ci/dispatch/r3-u1-fix/d90efc1a1b23d82c2ea660a4c1cf707fa07c0a96`, completed successfully. Job `141786725293`; artifact `15369014656`. The bounded log summary reports:

| Suite | Exit | PASS markers | Seconds |
| --- | ---: | ---: | ---: |
| r3-u1-open-history | 0 | 12 | 33 |
| r3-u1-closed-history | 0 | 9 | 15 |

`finding_u1_fix=CANDIDATE_VERIFIED`; `profile_result=PASS`. The open-history test verifies restoration of pending activity, preservation of historical records, idempotence, qualified deferral and subsequent verified closure. The closed-history test verifies atomic refusal of an ambiguous legacy closure. This is verification of the candidate in isolated synthetic labs, not a released migration, comprehensive upgrade coverage, or final P06.5 acceptance. Integrate the additive migration with the production-disabled development migration sequence, verify affected regression, upgrade and replay, and complete final integrity checks before acceptance. Do not automatically reopen already closed history. No live database modifications.

## U1 additive migration integration (validation pending)

CI [46403756553](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46403756553), SHA `64d26a9957bcb767a34eca169983937a24904e20`, generated `20261130105056_p06_5_u1_legacy_provenance.sql` using the pinned Supabase CLI 2.79.0 without database access. The official migration preserves the verified SQL body from the candidate (header comments only differ). The release profile uses that exact migration in open/closed upgrade fixtures, and applies all migrations in the full runtime, clone replay and upgrade runner. Replay now additionally verifies every qualified deferred activity has a matching scoped disposition and selected activity ID. The final integrity profile checks protected paths against R3, syntax, lint and scoped secret scanning. Both profiles must be inspected before acceptance. No live database is connected or modified; ambiguous closed history remains a maintenance blocker, not automatically repaired.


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
