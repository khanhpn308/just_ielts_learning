# Intent-driven learning checkpoint — 2026-12-02

Status: S01 baseline audit performed; S02 router candidate quick CI passed (23 tests); S03 scoped read RPC candidate committed, regression CI in progress. No hosted activation or atomic session-save implementation. Do not claim full acceptance.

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
- S02 quick CI: runs 46849551309 and 46849785471 failed on a stale deterministic test expectation (conformance.py:58; KeyError); bounded diagnostic commit 013268e065702d96b64af41945176e38cbfbb6e1 and corrected test commit d6e48d02bd06aba785fab26deb86c148e6ef662b. Run 46849904705 passed all 23 tests on d6e48d0. No hosted acceptance. Legacy explicit save preview and saved checkpoint routes remain. Do not use the old per-item save as a substitute for atomic session persistence.
- Read adapter cloud-runtime/recovery-read.py currently performs get_my_profile plus selected separate P05 queries, revision checks afterward; not yet a single consolidated transaction. Reuse P05 authenticated access; qualify one bounded snapshot before activation.
- cloud-runtime/study_save.py currently pins PILOT_SESSION, fetches snapshot and profile and per-item state, runs proof/approval/grant and readback. study_save_plan.py requires append_observations, exact initial owner revision and rejects session close/pause/resume. These are the concrete legacy dependencies to replace, not extend.
- Database existing tables include learner_private study_sessions, learning_items, vocabulary_state, review_history, practice_attempts, attempt_items, error_groups/occurrences/retests, progress tables, learning_events, submission_batches; reuse after inspecting constraints/functions and projection semantics. No new database schema yet. Preserve owner/install RLS, event identities, transaction atomicity, idempotency, canonical source identity, deterministic SRS and receipts.

## S03 read candidate
- Code commit 883cbe03356d46aa631cf3f96939ae38e5844d73 replaces the broad startup snapshot candidate with scoped ielts_p05_api.get_learning_context_v1(request json), SECURITY INVOKER STABLE. It delegates to authenticated P05; limits allowed intents/scopes, bounds results, distinguishes unavailable sections, verifies revision consistency, and makes no learner writes.
- Added candidate integration in supabase/tests/run-p05.sh (disposable lab only) and supabase/tests/p06_1_mcp.py (scope, owner isolation, revision, call counts, read hash parity). No production migration or permission changes. No new MCP tool exposed yet. Live P05 does not grant get_attempt_history; unsupported sections must not be invented.
- Regression dispatched for exact 883cbe0 through existing single-use CI ref; run 46850394958 in_progress at last check. https://github.com/khanhpn308/just_ielts_learning/actions/runs/46850394958. This checkpoint update is documentation only, not the tested code SHA.

## Next executable action
1. Inspect run 46850394958 conclusion and logs, fix any S03 isolated integration failures; retain quick regression. Qualify bounded SQL and the hosted MCP read adapter before applying an additive migration. Expose get_learning_context only with qualified auth and scope validation.
2. Finish S02 audit of remaining legacy router/save proposals and skill workflows, S04 database-free teaching verification. Implement S05 explicitly learner-authorized atomic session save with optional base revision, existing relational/ledger infrastructure, idempotency, conflict handling, receipts and rollback tests. No per-question persistence or synthetic writes to real learner.
3. Do not deploy until compatible DB migration and runtime qualified; verify active harness ref and genuine learning E2E. Revision 20 must remain unchanged until real learner-authorized save. No synthetic learner writes. No local DB engine available in this execution; use isolated CI lab for SQL tests.

Target: INTENT_DRIVEN_FULL_LEARNING_E2E_PASS — NOT ACHIEVED.

## S03 runtime candidate
- Regression 46850394958 completed SUCCESS on 883cbe0. Added authenticated `get_learning_context` MCP transport, native one-RPC adapter, input and result scope validation, and synthetic HTTP coverage. Feature gate `IELTS_ENABLE_SCOPED_CONTEXT=1` defaults off; no hosted SQL activation or deploy. Existing tools unchanged. S05 remains pending.

## S05 atomic execution candidate
- Added private, security-invoker `execute_atomic_v1` over existing registered and explicitly authorized manifest execution, with one SQL invocation, transaction-wide rollback on any failed chunk, exact receipt verification, idempotent retry, and legacy-prefix refusal. Candidate lab only; no hosted migration or runtime activation. P065 test suite now includes second-chunk fault rollback, authorization denial and 96-event atomic closure/retry. Existing learner capture, dynamic session IDs, optional revision and trusted consent wiring remain unfinished.
- Dockerfile includes new scoped context adapter. Both cloud-runtime build and P065 validation must pass before hosted migration or deployment.

## CI correction
- Cloud-runtime build 46852555872 SUCCESS on a8cba8b; P065 run 46852565727 FAILED after 13 PASS markers (CalledProcessError). Inspection found malformed single-dollar SQL quoting in the new synthetic fault trigger, corrected with named dollar quoting. Added bounded synthetic source-line diagnostics. Re-run required; no deployment or learner writes.
