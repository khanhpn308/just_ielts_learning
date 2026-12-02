# F09 — Feature freeze and acceptance baseline

Status: FEATURE_FREEZE_BASELINE_PINNED. Date: 2026-12-03 ICT. Owner authorized feature freeze, not migration, waiver of mandatory qualification gates, or production cutover. F09–F12 are execution milestones consolidating the existing F01–F08 requirements, not additional product subsystems.

## 1. Immutable baseline

| Component | Repository / ref | Immutable commit |
| --- | --- | --- |
| Development implementation | khanhpn308/just_ielts_learning / feat/file-based-persistence | 62b14ca8b0cf13ea8183adc19fcaf99b8103bff0 |
| Pre-freeze documentation | same | 269cd723cc7df267886e691903b243f711ef8101 |
| Synthetic runtime | khanhpn308/ielts-file-integration-synthetic / main | 0dc6275e4621e56d798356e7d0d4244967efe875 |
| Runtime freeze reference | same / freeze/f09-20261203 | 0dc6275e4621e56d798356e7d0d4244967efe875 |
| Installed synthetic corpus snapshot | same / learning-content | dd063a444871fd3c67b253fbd9f543a77672e76e |
| Synthetic state snapshot | same / learning-state | 5df304f474bfd787c1e5bd5a3f1e17d665fc40ab |

Verified before freeze: runtime validation run 46931972223 SUCCESS on the exact runtime SHA; 42 tests reported in TRANSPORT_RECOVERY.md. Development comparison from implementation commit to pre-freeze HEAD changes only F07_F08_CONTINUATION.md and TRANSPORT_RECOVERY.md. Manifest revision 4, observation sequence 10, last save 13e2cd45-39a6-45da-98e5-fa74d7b6e4ff, active session null. No production read/write. Existing Supabase/Render and canonical store unchanged.

The freeze reference is a named pointer to the immutable runtime commit, not a GitHub-enforced branch lock. Do not move it. Tests must cite exact SHAs rather than assume that a branch name is immutable. Runtime main is not changed by F09. Learning-content and learning-state snapshots are evidence only: the freeze does not prohibit authorized future study saves, explicit corpus updates or isolated synthetic test activity.

## 2. Frozen scope

- Natural-language intent routing, bounded reads, source-pinned learning, assessment isolation, no answer-key read before matching submission.
- Vocabulary, collocation, paraphrase, grammar, topic learning, Reading, Listening (prompt/availability; no MP3 hosting expansion), Writing and Speaking routes as currently implemented. No assertion that every skill/content item has been accepted.
- One tracked session, in-chat working buffer, explicit exact-payload save approval, atomic publication, stable IDs, CAS, receipt verification, cross-chat resume.
- Existing SRS, review priorities, error groups, analytics, checkpoint and study plan; existing schema/policy and BR-001–147 unchanged.
- Explicit learning-content sync, direct UP_TO_DATE preview for unchanged upstream, protected paths; no scheduled upstream sync.
- Existing Issue primary trigger, bounded owner/digest-bound recovery branch and Comment Retry code; no new transport or always-on service. Recovery qualification limits remain in force.
- Existing scheduled maintenance, deterministic validation, index/page configuration (500-row benchmark candidate remains provisional, not a new policy).
- No laptop dependency; GitHub connector + Actions + existing Python engine. Production remains untouched.

## 3. Change-control policy

Stop feature development, new architecture, speculative optimization, larger benchmark matrices, corpus renormalization and unrelated refactoring. Continue acceptance against pinned commits. New corpus material within existing schema and explicit sync is normal operation, not feature expansion. Test fixtures, isolated qualification workflows and evidence reports are permitted; never use production data for synthetic acceptance.

Only evidenced correctness, security, data-integrity, authorization, or blocking end-to-end defects may justify a candidate code change. Record failure reproduction, narrow change, impacted BR/gates, review and regression evidence, old/new exact SHA, and reason for rebaseline. Preserve original freeze ref; use a new named candidate and explicit decision before replacing the accepted baseline. Do not silently lower requirements, enable unqualified production fallback, change save consent, or declare PASS without evidence.

R02 is an optional-path candidate for owner risk review: the current implementation remains frozen. Its event delivery is unverified; do not rely on it for successful recovery or retry a verified request. Branch recovery has hosted read-only evidence but is not yet qualified for production writes. Do not remove R02, waive its acceptance or change routing behavior in F09. If the optional path is to be excluded from the release, document the exact exclusion, risk, and approved scope separately; no silent waiver.

## 4. Exit gates and next execution order

F09 completion means the baseline and change-control policy have been recorded and read back, not that all tests passed. No expanded benchmark requested. Existing F08 runner design/stress evidence is retained; real target-size publication, equivalent DB baseline and mandatory F08 gaps stay open unless explicitly resolved, not replaced by in-memory timing.

| Gate | Evidence now | Required follow-up |
| --- | --- | --- |
| R02 | CI PASS; no issue_comment run observed | Hosted delivery proof or explicit scoped owner decision on optional path |
| R05 | Real hosted CAS PASS; cross-trigger terminal replay PASS | Actual overlap of distinct trigger workflows; do not conflate with sequential replay |
| Write recovery | Read-only Project recovery PASS | One approved fictional tracked save through bounded recovery, verify one receipt/revision and no duplicate effects |
| F07/F10 | Lock/save/resume, errors, due, direct sync demonstrated | End-to-end learning acceptance, all skill routes and prompt/assessment isolation, no per-answer storage, separate-chat recovery and explicit changed-content sync |
| F07/F11 | Partial | Permission-loss safe behavior, scheduled 00:15 maintenance evidence, final Project configuration and traceability closure |
| F06/F08/F11 | Runner design/stress PASS, cutover plan documented | Mandatory import parity, target-size hosted correctness, comparable baseline and remaining mandatory gates; use existing test scope, not new performance targets |
| F12 | Not authorized | Owner-approved canonical-store choice and cutover only after required acceptance, backup/restore and rollback evidence |

F10: Full Learning E2E on synthetic only. Start with a bounded fictional vocabulary/grammar lesson and actual submitted evidence, explicit frozen save summary and owner confirmation; verify authoritative receipt and separate-chat recovery. Then qualify Reading, Listening, Writing, Speaking and content sync in existing routes. No invented learner submission, no premature key read and no production changes. F11: production readiness and existing mandatory outstanding gates. F12: separately authorized cutover. No new product subsystem or open-ended optimization.

## 5. References

- [Existing qualification requirements](QUALIFICATION.md)
- [Prior transport evidence](TRANSPORT_RECOVERY.md)
- [F07/F08 evidence and rollback plan](F07_F08_CONTINUATION.md)
- [Runtime validation run](https://github.com/khanhpn308/ielts-file-integration-synthetic/actions/runs/46931972223)

Final marker FILE_BASED_LEARNER_STATE_QUALIFIED remains NOT_ACHIEVED. Freeze completion does not authorize production deployment or suppress outstanding acceptance failures.
