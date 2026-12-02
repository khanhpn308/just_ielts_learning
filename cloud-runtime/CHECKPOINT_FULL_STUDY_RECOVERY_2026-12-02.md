# RECOVERY_CANDIDATE_DEPLOYED_FULL_SAVE_PENDING

Recorded 2026-12-02 Asia/Ho_Chi_Minh. This is an intermediate checkpoint, NOT full study save or new-chat acceptance.

## Actual changes and evidence

- Work branch: feat/full-study-save-recovery; runtime branch feat/cloud-durable-save-e2e fast-forwarded without force.
- Runtime commit: a989262a971b4b10a9117ea49518a101a6199fc8.
- Initial CI run 46802002414 failed at py_compile attempting to write __pycache__ under non-root runtime. Fixed with compile() without filesystem writes, Docker input allowlist and additional offline adapter tests.
- CI 46802243037: completed success for exact runtime commit; locked runtime build, regression tests, HTTP disabled-startup checks and non-root dependency verification passed.
- Supabase migration candidate_recovery_read_permits applied successfully via connector. Owner-only P05 permits 5 -> 11, all normal page limits. No direct authenticated submit_learning_events RPC privilege.
- Supabase SQL readback: 3 events, 3 distinct event IDs, 1 session, revision 3. No learning events written during this implementation.
- Render Candidate deployment dep-dc7ovnrm8hqs73d5lvs0: live 2026-12-02T03:27:12.692066Z. Auto deploy disabled; only Candidate triggered. Live-read service untouched.
- Post-deploy actual MCP get_my_profile: OK, supabase_p05, revision 3, target band 7.5, active_track null. get_progress_summary: OK, revision 3, 1 session opened, 1 introduced item, 1 reencountered item. get_pilot_save_status: SAVE_VERIFIED, revision 3, 1 receipt.

## Read-only tools implemented in deployed code

resume_learning, get_due_reviews, get_learning_history, get_error_log, get_study_plan. Existing P05 owner-scoped request/result contract, existing P06.6 Recovery class, bounded responses, rejection of mixed snapshots and unknown/foreign calls. Recovery worker receives only borrowed native JWT binding and publishable key, no save credentials; it does not log out the issuer session. The history result is bounded, not a complete inventory. get_study_plan is limited to P05 synthetic curriculum scope.

Current ChatGPT connector schema still exposes only the original five tools. Container direct HTTP discovery failed DNS resolution; no automated ChatGPT metadata refresh tool is exposed. Refresh existing Candidate plugin tool metadata once, then run authenticated calls for all five newly exposed tools. New-chat restoration is NOT yet verified.

## Full study-session save remains incomplete

The existing Catalog/evidence validator, native continuation, P063 hosted context and P064/P065 approval policy are specifically qualified for one authored item and one revision-2 continuation. Do not remove exact approval restrictions, forge attestations, fabricate learner responses or enable direct P03 writes. A generalized immutable multi-event save needs verified source/observation capture, session lifecycle and exact confirmation evidence, owner-scoped validation, new qualification fixtures, and actual user-confirmed learning-session testing. No prepare_study_save / confirm_study_save / get_study_save_status is exposed yet. Do not label this checkpoint FULL_STUDY_SAVE_AND_SESSION_RECOVERY_E2E_PASS.

Next required acceptance: refresh Candidate tool metadata and verify recovery readback at revision 3; implement generalized evidence/catalog/consent qualification and immutable multi-event preparation, exact confirmation and receipt recovery; perform actual learner session and explicit confirmation, verify duplicate handling, Supabase persistence and separate-chat readback.

## New-chat pilot acceptance — 2026-12-02

Checkpoint status superseding the initial pending recovery status: HOSTED_MCP_RECOVERY_PILOT_VERIFIED_FULL_SAVE_PENDING.

Learner supplied screenshots of a separate ChatGPT conversation reporting direct calls to resume_learning, get_due_reviews, get_learning_history, get_error_log and get_study_plan, all status OK, source supabase_p05, pilot true, revision 3, write_performed false. Reported session restoration RETURNING / ACTIVE, session revision 1, next action CONTINUE_ACTIVE_CHECKPOINT, vocabulary item VOC-AUTH-EDU-001, 1 introduction, 1 encounter, 0 assessments. Due review cram, stage 0, item revision 2, 0 reviews; 1 session in history, 0 open errors; target band 7.5, active track null. The separate conversation reports 5/5 PASS and 0 revision mismatches. Current conversation independently re-read get_progress_summary: OK, revision 3, 1 session opened, 1 introduced item, 1 reencountered item, 1 due, 0 overdue. Render logs show refresh request at 03:31:03Z and current progress read at 03:40:22Z; queried app logs did not expose separate-chat recovery calls, so the five-call result is based on learner-provided screenshots, not independently corroborated by those logs. Existing conversation has stale tool metadata; no additional refresh is required for this acceptance.

Remaining limits: SYNTHETIC_CURRICULUM_SCOPE, BOUNDED_FIRST_PAGE, save_state UNKNOWN, RETENTION_DEFINITION_PENDING, VERIFIED_GRADING_UNAVAILABLE. Empty error log only verifies retrieval, not restoration of a populated error log. Full session save, real curriculum, receipt-aware recovery, and real learner multi-event acceptance remain pending. No learning data mutation or redeploy made for this documentation update.

## Full-study preparation qualification — 2026-12-02

Status: FULL_STUDY_PREPARATION_CI_PASS_WRITE_GATE_PENDING.

- Runtime candidate preparation commit 5df994026692fe0976d0d6f99d560cafa5e32ec9; working branch feat/full-study-save-recovery. Existing deployed recovery runtime remains a989262a971b4b10a9117ea49518a101a6199fc8. No deployment branch change, Supabase migration, or learner event write during this step.
- cloud-runtime/study_catalog.py: separate pinned authored catalog (26 vocabulary, 12 collocations); 20 tutor-verified vocabulary records can resolve exact introduction payloads; 6 tutor_authored vocabulary pending verification; 12 collocations pending reviewed POS/sense identity mapping. Keep the existing cram identity and source pin byte-equivalent. Validate exact Git blobs, authorized-original records, index IDs, track/unit, lexical normalization, and duplicates; do not copy private corpus or new answer keys. Missing optional source title is not fabricated. Collocation identity aliases with conflicting kind require explicit reconciliation under D05.
- cloud-runtime/study_save_plan.py: internal pure preparation wrapper for trusted P06.4 snapshots; manual-only, frozen manifest digest, exact owner/installation/resource/session/revision/order/event IDs and per-batch digest checks, no close/transition, no grant or write. Not an MCP tool and not an ingress authority. A model cannot use this as proof of observed learner activity.
- CI 46804844381 failed on missing optional unit_title. Fixed in 2c35daae12b123466094a8df787bca1f043d4e78. CI 46805109529 completed success for exact 5df994026692fe0976d0d6f99d560cafa5e32ec9, including locked Docker build, offline catalog tests, three synthetic manifest tests (10 events, required pending/duplicate rejection, foreign owner/tamper rejection), existing regressions, disabled endpoint startup and nonroot tests. Synthetic fixtures are not actual learner events or a cloud transaction.
- Current authenticated P05 get_my_profile verified OK revision 3 after code changes. No claim of full-save E2E.

Remaining gate: P06.3 observation schema currently has fixed activity_ref enum and local-fixture client; hosted ingress authority, attestation validation and P064/P065 approval/execute procedures are still exact synthetic scope. Generalize in a separate versioned authority with server-held source and action binding, exact immutable confirmed manifest, RLS and scope checks, and P05 receipts. Do not widen current RLS policy or accept fabricated observations, learner answers or grants. Complete reviewed collocation identity and collision mapping, real curriculum/attempt/error qualification, durable confirmation/status, receipt-aware recovery, and actual learner-confirmed 10 vocabulary + 5 collocations + exercise/error E2E before deploy/acceptance. No user action needed for this offline checkpoint.


## Hosted study single-event save acceptance — 2026-12-02, 12:20 ICT

**Current checkpoint: HOSTED_STUDY_SINGLE_EVENT_SAVE_VERIFIED**

This section supersedes earlier pending statuses. It is not FULL_STUDY_SAVE_AND_SESSION_RECOVERY_E2E_PASS.

### Deployment and scope

- Repository: khanhpn308/just_ielts_learning. Work branch: feat/full-study-save-recovery. Deployed branch: feat/cloud-durable-save-e2e.
- Exact deployed runtime: cf7fcbf84ab8ace532d28a6e321bb292e0cd3a8a. GitHub Actions 46815238517 completed SUCCESS. Render Candidate deploy dep-dc7qh3p5efls739ecckg live at 2026-12-02T05:12:40.408587Z. Candidate service srv-dc7mpb15efls73dup6dg; live-read service remains separate.
- Supabase project lltwknjrtxqmsosmjuwv: r04_hosted_study_lexical_candidate migration applied; 29 pinned eligible records (20 vocabulary, 9 collocations). 6 vocabulary items await verification; 3 collocation cross-kind conflicts remain excluded. Scope is the isolated enrolled pilot learner/session, not production multi-learner release.
- Three study save operations implemented: prepare_study_save, confirm_study_save (private app/widget only, intentionally absent from model-visible tool list), get_study_save_status. User confirmation uses a private single-use capability, not an external operator or password prompt. V3 gives 30-minute preview lifetime and fresh bounded authorization at confirmation, supports token renewal within the same native session, and returns stable failure codes.
- Earlier dark-mode issue resolved in learner screenshot; cached V2 widget label still shown, with legible text and working confirmation against V3 backend. No need to rework the successful confirmation path solely due to the cached label.

### Actual hosted acceptance evidence (not synthetic fixtures)

- Learner explicitly checked the confirmation box and clicked Lưu buổi học in the in-chat widget. Screenshot reports one receipt verified, revision 4.
- Review ID: 74453ae2-7189-40a4-ba92-2568efa84c79.
- Item: VOC-AUTH-EDU-001 (cram); event type ITEM_REENCOUNTERED.
- Independent authenticated MCP get_study_save_status returned SAVE_VERIFIED, revision 4, exactly one COMMITTED receipt.
- Session ID: c1ced769-165e-49c4-89fd-3390ef970153.
- Manifest ID: e4704200-6b6c-521e-bec9-83ca693e688e.
- Manifest digest: 09823d69c5ae11f9c8b63db0a86d13e4d78c58c30e68c4fc8a46f2702b5c8d5a.
- Batch ID: 4f5a1568-dd3c-5511-a432-74842d50d7f9.
- Event ID: a9897f4e-726b-5f0d-a75f-a6d4dd88aecf.
- Receipt payload hash: 86032bb128abaeff26db0c2a548110d9c53fdb44a4372ef1bec224e8b8779c59.
- Receipt received_at: 2026-12-02T05:19:34.697858Z; policy learning-policy-v1; commit_sequence 4; committed_revision 4.
- Actual read-only resume_learning returned OK, source supabase_p05, revision 4, write_performed false, same active session, session revision 1, 1 introduction, 2 encounters, 0 assessments, 0 errors, 0 attempts, 1 due review. Next action CONTINUE_ACTIVE_CHECKPOINT.
- Earlier separate-chat recovery verified at revision 3; revision 4 recovery above verified within current chat only.

### Remaining gates and next action

1. Actual multi-event hosted lexical acceptance: conduct real lesson with 10 vocabulary and 5 collocations from eligible catalog, then show exact preview, obtain actual learner confirmation, verify every receipt, revision delta and duplicate handling. Do not fabricate learner work or confirm on behalf of learner. Existing CI fixture for 15 lexical records is not hosted transaction evidence.
2. Correct receipt-aware recovery: save_state UNKNOWN despite verified receipt; reconcile engine_status PENDING despite fully verified COMMITTED receipt. Do not silently relabel engine state. Verify across a fresh conversation after multi-event save.
3. Extend verified exercise/assessment/error capture, projection and authorization; currently unsupported work must block preview rather than be silently omitted. Qualify actual learner answers and errors, not generated responses.
4. Production curriculum, bounded pagination, lifecycle and multi-learner portability remain limited. Full-study E2E remains pending.

Checkpoint operation is documentation only: no additional learning events, migrations, configuration changes or deployment. Preserve revision 4 and the existing approved receipt. Next priority is actual multi-event lexical save acceptance, then exercise/error qualification and final full-study recovery.


## Phase A — Hosted multi-event lexical save acceptance — 2026-12-02

**Current checkpoint: HOSTED_MULTI_EVENT_LEXICAL_SAVE_VERIFIED**

Learner studied and explicitly acknowledged ten vocabulary items and five collocations in ChatGPT, then confirmed the exact in-chat preview. All 15 were ITEM_INTRODUCED; no exercise or assessment claims. Runtime cf7fcbf84ab8ace532d28a6e321bb292e0cd3a8a; existing CI 46815238517 SUCCESS, Render dep-dc7qh3p5efls739ecckg live; no new migration or deployment for Phase A.

- Review ID: 9bbca0fa-0e84-417d-9131-b437288e73d3. Session c1ced769-165e-49c4-89fd-3390ef970153. Manifest 08fea02c-ffd0-59a5-9096-7de670e28861. Digest 5ee9de62feaa141459543139bc1638af5c82a4031adf6110cbacbc8d2554c364.
- Revision 4 -> 19; batch abf123ee-cadb-53aa-80e8-ef76560c9b98; committed 2026-12-02T05:42:59.484679Z. Authenticated P05 status SAVE_VERIFIED, 15/15 COMMITTED receipts, sequences 5–19. Repeated status reads return same IDs and revision; no write/retry invoked by agent. Actual duplicate absence confirmed by scoped SQL (19 ledger events, 19 distinct event IDs, 15 batch events, 15 distinct batch entry keys; earlier single-event ID present exactly once). Private confirmation replay remains qualified by existing regression tests, not re-executed on hosted data.
- get_learning_history revision 19: 10 vocabulary + 5 collocations introduced today, all matching the receipt event IDs; resume_learning: 16 total introductions, 2 encounters, 0 assessments, 0 attempts, 0 errors, active session preserved. SQL joined ledger to lexical projection and SRS: every new row level 0, stage 0, not_assessed, next review 2026-12-03; existing cram due 2026-12-02. P05 reports 16 scheduled, 1 due, 0 overdue.

| Revision | Event ID | Payload hash |
|---|---|---|
| 5 | dbd77f2d-ecf8-5d9a-b0e6-b449c4d77a2c | 6a5f993cebbbddf8b720fefb54992905a8aeb6235b1eac71a26f63f3c9327d4d |
| 6 | 1229d9c7-63d6-59af-a889-59a943a10ac0 | 3b95324fedabb832f8f788643491605846a6022ddf0418d49aaae00db13b2fa4 |
| 7 | 4b1d3f5e-0ba0-5a58-8cad-1f50b92366ae | f091219e8f1b588aba363eeb53413e71aa5d861157780aae0b25c0b1061eda36 |
| 8 | b7370407-da49-5b1b-ba50-57ebf23cace3 | 9c28addb6a36304ad3a7f6106a059395058ec005572181b984fe208a6f3421b3 |
| 9 | bda1f328-ad94-5ae5-be80-86fd58f5c335 | 8b827c7e9afe5c252ca3fe40fa336733ffba65ca156bc8a47f6cf17cb4c4d666 |
| 10 | b81fda21-04c4-5f44-8097-dd372ddc6899 | 8e7257e70e5add4c6a837753e2fce2d28cb63e46c221c083536d9ed320871d02 |
| 11 | d2469918-79bb-5673-b731-a0ed445be650 | 73de8a4d566c247bced7acd4c332050f1c697ecd81b8616d287d983991c2fba5 |
| 12 | bb713e3d-b139-5697-ae7f-b73e3e4fab38 | 6b3b85c84d9dfaf34d98aa2ac5375c351192ba1973646126bdd3b938d8e53034 |
| 13 | 15584b3f-064d-52f6-aeda-196b0359c63d | 4536af82946af1b9b6f78a472e8ea2d62639e043d1c875aab12b155dea65e64a |
| 14 | 7010c382-3c0c-5862-993f-b3a0d7884a19 | cfc593efc3708073fb389b8b462143dab2ccad0ddb57d7bc24dd9bdde265f510 |
| 15 | 09e52fe4-5fe3-5f22-ac09-75a8bfa8b4c3 | 0c1a6eaf789f356d3dde20fa2e2fea69e442342d4650300885a4053975a04cd9 |
| 16 | 0ef991b0-51f1-5127-bc51-c19fcf9adb91 | 7129043b25de2bfecb1c2ba30af6f2510e4287bd7cb9ba3757717e08eb6fa057 |
| 17 | 62ea00d8-ffa9-5fc9-88bb-3f84bb1ca74b | 9c1eb41bf5adebb45a52d9bd80ddd8459556bef20c959174c62824a431dddcf4 |
| 18 | 31420b66-5897-5827-aa43-f19f31c09e09 | db35724b65e877a36c3e794cd5c7762722d1979e059f26b73604a47d182aaa1a |
| 19 | 21f7252b-a97a-5d1d-9374-2bee33db8412 | b5104d32b8948e340939cdb70360196b7665058e7a6e47ba7b467badf3083739 |

Remaining Phase B: engine_status PENDING despite fully saved and authenticated receipts; resume_learning save_state UNKNOWN and empty receipts because the adapter invokes Recovery.restore with no trusted receipt IDs. The persisted session checkpoint still points to the original pilot item; no lifecycle event was authorized. Investigate durable registered manifest discovery and verified recovery, with no automatic retries or scope widening. Full E2E not accepted.


## Phase B — Registered receipt recovery candidate — 2026-12-02

Status: REGISTERED_RECEIPT_RECOVERY_CI_PASS_HOSTED_ACCEPTANCE_PENDING. Phase A remains verified.

- Root cause: P065 report() uses raw PENDING for fully committed manual observations; code OBSERVATIONS_VERIFIED and fully_saved true are independent of the raw status. Recovery.restore was called with no receipt IDs. The new hosted bridge discovers the most recent registered manifest from owner/installation/session-scoped P065 list, reads exact reference/digest, verifies completion and each matching P05 receipt at the same owner revision; raw engine status retained alongside derived completion. No authorize/execute/retry operation in recovery. P065 list/read may initialize existing coordination metadata (ON CONFLICT DO NOTHING); no learning event writes.
- Files modified: cloud-runtime/study_save.py, native-preflight.py, issuer.mjs, test_study_save.py. Runtime candidate 84808a04b8998c0d196801841e831dd89d71f836. Regression covers verified read, hash mismatch, revision drift, pending without retry, raw status preservation. CI 46820619571 SUCCESS, exact SHA; deployment branch fast-forwarded without force. Candidate Render deployment dep-dc7r60lg1s2s73ft4m90 triggered; observed status update_in_progress. No SQL migration; separate live-read service untouched.
- Scope: most recent registered manual manifest (bounded 20 manifests, 30 receipts). Unregistered preview/decline/interrupted confirmation discovery, full session lifecycle checkpoint and separate-conversation acceptance remain pending. Existing per-review status handles decline/expiry; no automatic retries. Do not label full receipt-aware recovery E2E PASS until these are qualified.
- Next: verify exact deployment live, call get_study_save_status for existing review 9bbca0fa-0e84-417d-9131-b437288e73d3 and resume_learning; verify 15 matching receipts, revision 19, SAVE_VERIFIED; then independently repeat in fresh conversation. No new events needed.

### Post-deploy hosted registered receipt recovery verification

Status: HOSTED_REGISTERED_RECEIPT_RECOVERY_VERIFIED_NEW_CHAT_AND_UNREGISTERED_DECISIONS_PENDING.

- Render dep-dc7r60lg1s2s73ft4m90 live at 2026-12-02T05:57:25.165942Z, exact qualified commit 84808a04b8998c0d196801841e831dd89d71f836.
- Actual MCP get_study_save_status review 9bbca0fa-0e84-417d-9131-b437288e73d3: SAVE_VERIFIED, revision 19, 15 original COMMITTED receipts, effective engine_status OBSERVATIONS_VERIFIED, engine_raw_status PENDING retained. Actual MCP resume_learning called with {}: OK, revision 19, save_state SAVE_VERIFIED, same session c1ced769-165e-49c4-89fd-3390ef970153, same manifest 08fea02c-ffd0-59a5-9096-7de670e28861 and digest 5ee9de62feaa141459543139bc1638af5c82a4031adf6110cbacbc8d2554c364, same 15 receipt event IDs, active checkpoint, write_performed false. Backend process redeployed; both status and automatic registered discovery survived. SQL post-deploy check returned revision 19, 19 total/distinct events, 15 Phase A batch events. No new learning events or migration.
- Remaining: fresh ChatGPT conversation test at revision 19; durable discovery for declined/expired/unregistered interrupted confirmations (per-review reads exist, automatic discovery not yet qualified); complete genuine unfinished learning checkpoint rather than original synthetic pilot pointer; exercise/assessment/error persistence. Full Phase B and full-study E2E markers not yet claimed.


### Fresh-conversation acceptance — 2026-12-02

**PHASE_B_SESSION_RECOVERY_E2E_PASS** (registered, committed manual lexical manifest scope only).

Owner supplied screenshots of the separate ChatGPT conversation reporting successful MCP resume_learning with revision 19, SAVE_VERIFIED, 15/15 COMMITTED receipts (revisions 5–19), matching manifest and batch, active session, 16 scheduled items, one due review and write_performed false. Independent MCP read in the implementation conversation reconfirmed revision 19, status OK, same manifest/digest/session, all 15 distinct receipts and no learning writes. Separate-conversation acceptance evidence is owner-supplied; current MCP read is direct. No new deployment, migration or learning event.

Phase A remains accepted. Phase B core committed-manifest recovery gate accepted; production completeness is not claimed. Residual limitations: discovery of unregistered/declined/expired confirmations, synthetic checkpoint pointer, raw P065 status, bounded pilot scope, actual hosted write-replay qualification. These remain tracked, not silently waived.

Next workstream: Phase C — Exercise and Error-log Persistence. Qualify actual learner submissions and evidence before ITEM_ASSESSED, ATTEMPT_RECORDED, ERROR_OBSERVED and ERROR_RETESTED where supported. Keep explicit learner widget confirmation, exact manifest/receipt validation, stable IDs, fail-closed unsupported observations and SRS reducer policy. Do not fabricate responses, grade unverified work, use admin SQL to write learning state, or reset the existing learner. Preserve revision 19 until a new authorized learning save. Review existing P06 evidence, projectors and tests before choosing implementation scope. Full-study E2E and production curriculum remain pending.


### Phase C1 — Hosted assessment database activation (2026-12-02)

**HOSTED_ASSESSMENT_DATABASE_ACTIVATED**; learner-confirmed save E2E pending.

- Runtime ade42d8cc0828e6b47284d782c8e5d367f89acf8, CI 46828152083 SUCCESS, Render dep-dc7s1v59el5s7392hjng live. MCP tool schema in current conversation still lacks open_study_exercise; refresh tool discovery before exercise. No runtime code change required for this SQL-only activation.
- Exact hosted migration source 21cb1ffd88fe7c711c52c2aa77747afaf7dade27, pilot/chatgpt-issuer/r04-hosted-study-assessment-c1.sql. Rollback rehearsal returned C1_ROLLBACK_QUALIFICATION_PASS; original function hash and absence of new index rechecked after rollback. Applied via Supabase MCP migration r04_hosted_study_assessment_c1, version 20261202071250, success true. Catalog checks validated all 29 existing introduction/encounter paths and denied all assessment payloads outside pinned VOC-AUTH-EDU-001; rejected tampered keys, productive claims, new-context claims and errors. Existing ACL and role membership restrictions retained; daily assessment unique index valid.
- Scope: one prior-day exact-form review of pinned EX-AUTH-VOC-EDU-01:3, existing owner/installation/session only. Trusted server validates actual learner response, mode and outcome; database validates event payload and binding, not arbitrary semantic correctness. Single-event assessment approval, exact revision at capture, unique item/day proof. No broad grants. No test learner submissions or fabricated events. SQL tests are authority predicate and invariant checks, not a full authenticated write/replay test.
- Post-migration direct SQL: revision 19, 19 events, 0 review-history rows, valid assessment predicate true, unique index valid, authenticated direct write/proof denied. MCP resume_learning: OK, revision 19, SAVE_VERIFIED, 15 existing receipts, write_performed false. No new learner event or review.
- Next: refresh ChatGPT connector tool discovery; open_study_exercise({}); actual learner enters answer via private widget; only after exact review and explicit learner confirmation verify COMMITTED receipt, revision 20, review history and SRS, recovery. ERROR_OBSERVED/ATTEMPT_RECORDED/ERROR_RETESTED remain unqualified. Full Phase C not accepted.


### Phase C1 widget remount recovery

Actual learner submitted the pinned exercise and the widget showed recalled, no assistance, revision 19 → 20. The ticket was persisted but no approval or assessment event reached backend. The remounted v3 widget returned to the original exercise and repeated submit was correctly rejected as EXERCISE_ALREADY_SUBMITTED. Direct SQL showed one consumed exercise and a recent unconsumed review ticket; MCP revision 19 remained unchanged. Runtime fix 2bb0358c11eab670902f8df75b6aab3f9c3a3ecd, CI 46833841491 success. v4 widget prevents in-instance regression and supports review recovery; authenticated open_study_exercise first recovers the latest eligible unconsumed assessment ticket within same grant, owner, native session and original expiry, using atomic ciphertext CAS locator rotation. Draft, observation, manifest and confirmation identity retained; no auto-confirm or learning writes. Render deployment dep-dc7sl2t9el5s739481c0 triggered. Hosted recovery and learner-confirmed save still pending; expired review is not silently extended.


### Phase C1 — Hosted learner-confirmed assessment save acceptance — 2026-12-02

**PHASE_C1_HOSTED_ASSESSMENT_SAVE_E2E_PASS** (one pinned objective review, recalled without assistance).

- Actual learner completed EX-AUTH-VOC-EDU-01:3 in private widget. v3 remount interrupted confirmation; v4 runtime 2bb0358c11eab670902f8df75b6aab3f9c3a3ecd, CI 46833841491 SUCCESS, Render dep-dc7sl2t9el5s739481c0 LIVE, restored the same pending draft without regrading, extending expiry or new learning observation. Learner confirmed the recovered preview. Migration 20261202071250_r04_hosted_study_assessment_c1 remains active.
- Review 59fcbe65-92be-40f5-b68f-5a942f922698. get_study_save_status twice returned SAVE_VERIFIED, revision 20, one COMMITTED receipt, effective engine_status OBSERVATIONS_VERIFIED, raw PENDING. Manifest b0db5f0b-b6b2-57a7-9b6a-00900277d33e, digest 5916a94ab843d4be112d530c3c2f52132f9539ce6ebfcc104fc5311e282c2a75, batch beb1aab5-5f2b-5c1c-a83b-0033769baf7e, event 99299f36-eae4-5385-a59f-c05e2e30afe1, payload hash 97b7d73a7183a8f90dfd796022b7f8f6248949f096a440fe927d59a76c16e552, sequence 20, committed 2026-12-02T07:40:44.597101Z.
- Direct SQL ledger: ITEM_ASSESSED, revision 20, cram entry key, recalled, assistance none, review, new_context false, evidence p06-3-authored-exact-form-v1. SQL payload hash matches receipt bytes. 20 total events, 20 distinct event IDs, one assessment. Prior Phase A review returns all 15 original committed receipts at sequences 5–19; current owner revision 20.
- Review history has exactly one matching event: timing initial, counted_review true, counted_lapse false, level 0→2, stage 0→0, due 2026-12-02→2026-12-03. SRS revision 20, review_count 1, lapse_count 0, last_outcome recalled, last_review_date 2026-12-02, next_review_date 2026-12-03. MCP get_due_reviews revision 20: due 0, overdue 0.
- resume_learning({}) returned OK, revision 20, SAVE_VERIFIED, matching latest manifest/digest and identical single receipt, active original session, assessment count 1, write_performed false. No additional learner write during verification.
- Scope limitation: actual hosted acceptance covers recalled exact-form review of one pinned item and recovered confirmation; assisted/failed branches were not exercised in a real learner save; no hosted repeat-write test or fresh-conversation C1 recovery independently run. ERROR_OBSERVED, ATTEMPT_RECORDED, ERROR_RETESTED still pending. Full Phase C, production scope, and full-study E2E are not accepted. Next priority C2 trusted objective error persistence with actual learner evidence and atomic paired assessment/error save; preserve revision 20 until a new learner-confirmed save.
