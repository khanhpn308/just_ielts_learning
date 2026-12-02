# Intent-driven learning checkpoint — 2026-12-02

Status: S01 audit started; S02 code candidate committed; CI and hosted acceptance pending. Do not claim any acceptance marker.

## Verified baseline
- Repository: khanhpn308/just_ielts_learning; branch feat/session-based-persistence. Architecture parent 8ee8af9198b97374a5461e0ac337987cf05d70fe; first S02 patch de0aa8275a65b33cd8a6eee3cb7b1c01f5a24f2e. Current checkpoint commit is the branch HEAD containing this file; verify before changes.
- main at 185a986e9e32a0f418fba2cec89d9c809d511f5a. Actual ChatGPT harness activation not verified; feature branch is not automatically active.
- Historical qualified C1 checkpoint 475b76dc629c96d7c8462d453ebcc2972b53a7d1. Preserve historical branch and checkpoint.
- Render candidate service live at runtime 2bb0358c11eab670902f8df75b6aab3f9c3a3ecd, deployment dep-dc7sl2t9el5s739481c0. No deployment changes.
- Authenticated get_progress_summary: source supabase_p05, status OK, revision 20, 16 scheduled items, 0 due. Supabase read-only count: 20 events / 20 distinct event IDs, 1 study session, 16 lexical items, 1 review history, 0 practice attempts, 0 error occurrences. No learner mutations or migrations performed.
- No new receipt verification; existing receipts preserved by not modifying data. Actual runtime access counts and full data parity not yet qualified.
- RLS advisory flagged learner_private.policy_versions and ielts_p03_private.synthetic_deployment (RLS disabled). Direct privilege inspection: anon/authenticated have neither schema USAGE nor direct SELECT or INSERT/UPDATE/DELETE privileges on either. No remediation applied; verify exposed schemas and indirect grants before considering changes.

## Implementation
- Existing Python routing.py had unconditional due reads in daily vocabulary/collocations and DEFAULT. Removed those reads; retained explicit due review behavior and protected answer-release assessment boundaries. Default can select only knowledge-only corpus/evidence/feedback intents. Added context-first continuation, explicit saved continuation distinction, adapter-provided current-error and current-vocabulary availability. Updated existing intent registry, fixtures and conformance tests; static schedule evidence now includes ROADMAP.md.
- This is a candidate; tests not yet observed passing. Legacy explicit save preview and saved checkpoint routes remain. Do not use the old per-item save as a substitute for atomic session persistence.
- Read adapter cloud-runtime/recovery-read.py currently performs get_my_profile plus selected separate P05 queries, revision checks afterward; not yet a single consolidated transaction. Reuse P05 authenticated access; qualify one bounded snapshot before activation.
- cloud-runtime/study_save.py currently pins PILOT_SESSION, fetches snapshot and profile and per-item state, runs proof/approval/grant and readback. study_save_plan.py requires append_observations, exact initial owner revision and rejects session close/pause/resume. These are the concrete legacy dependencies to replace, not extend.
- Database existing tables include learner_private study_sessions, learning_items, vocabulary_state, review_history, practice_attempts, attempt_items, error_groups/occurrences/retests, progress tables, learning_events, submission_batches; reuse after inspecting constraints/functions and projection semantics. No new database schema yet. Preserve owner/install RLS, event identities, transaction atomicity, idempotency, canonical source identity, deterministic SRS and receipts.

## Next executable action
1. Trigger the repository's existing CI using its single-use ci/dispatch/quick/<40-char-sha> ref for the exact checkpoint HEAD (ordinary feature pushes intentionally do not trigger CI). Inspect conclusion and failures; qualify broader regression after quick passes.
2. Finish S02 audit of remaining legacy router/save proposals and skill workflows; validate current-context vs historical requests, source scheduling and no-save cases. Then implement S03 consolidated retrieval and S05 a new explicitly authorized atomic session save with optional base revision, using existing relational/ledger infrastructure where safe. Verify in isolation before any production migration.
3. Do not deploy until compatible DB migration and runtime qualified; verify active harness ref and genuine learning E2E. Revision 20 must remain unchanged until real learner-authorized save. No synthetic learner writes.

Target: INTENT_DRIVEN_FULL_LEARNING_E2E_PASS — NOT ACHIEVED.
