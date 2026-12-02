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
