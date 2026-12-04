# Q02 — Tutor & Assessment Qualification Report
Date: 2026-12-04 ICT
Status: PARTIAL — NOT QUALIFIED
Scope: Tutor behavior, source fidelity, assessment boundaries, adaptive response. Qualification uses deterministic synthetic fixtures; no personal learner-state record was read or written by the tests.

## 1. Pinned baseline and final runtime
- Synthetic repository: khanhpn308/ielts-file-final-qualification (repository ID 1482214923).
- Updated synthetic runtime main: bd8959f63cf41ceaca64d8757b8c89201d8a3763 (parent 75275651d59aa191d9278e30177273e12bb01634).
- Learning-content unchanged: 60c562fd852214c3af42808ba1151364eaa44494.
- Learning-state unchanged: 6a5556ef198a0a4111d4c7792d14ce5c6cd58fc7 (revision 0, sequence 0).
- Development source branch: khanhpn308/just_ielts_learning, feat/file-based-persistence, final source/test commit d284448a0ce6ac5f1491c72a48120af665aa1fac. Implementation commit b8c5ae998a415584ba23c7b38088486167a95aa4; follow-up assertion correction d284448a0ce6ac5f1491c72a48120af665aa1fac.
- CI run: 47271004590, File-based save contract validation, push event, conclusion SUCCESS.
- Final test result: 76 tests run, OK (skipped=1). The one skip is the existing optional F10 snapshot test requiring a hosted baseline fixture; all Q02 tests executed.
- Original FA06 BR traceability retained unchanged at faec34883adf29ad3e97b7c767826323f6cfd378.

## 2. Original conversational observations (pre-fix)
### Reading — PASSAGE-AUTH-RD01 / QSET-AUTH-RD01
- Learner submitted only questions 5–8. The answer key file was not opened; questions 1–4 remained locked. This respects partial-submission answer isolation.
- Feedback cited passage paragraphs D/E/C and the sentence containing “evapotranspiration”. This is qualitative self-check only.
- Tutor displayed “0/4” despite the source being TUTOR_AUTHORED_REFERENCE / QUALITATIVE_SELF_CHECK_ONLY. This was an actual AS-03 boundary violation. The source is not authorized for objective scoring.

### Vocabulary — education_and_learning
- Source target items included rote learning, prior knowledge, curriculum, compulsory and vocational.
- Independent Vietnamese-to-English attempt contained four intentional “I don't know” responses and “route learning” for “rote learning”. This is negative/unknown evidence, not positive independent L2 recall.
- A subsequent five-item word-bank cloze was fully correct and classified as guided practice, not independent mastery.
- After low independent recall, Tutor recommended pausing new words and focusing on the same five items. This remains scoped conversational evidence for BR-100.

### Writing and Speaking
- The learner submitted a 14-word sentence-level Writing response, not a full Task 2 essay.
- The earlier tutor used a practical-skills-versus-academic-knowledge prompt instead of the pinned Writing task WR-AUTH-T2-001, without labelling it as supplemental.
- The earlier Speaking Part 1 prompt also differed from SP-AUTH-001 and follow-up questions drifted beyond the requested exercise.
- Text-only feedback correctly avoided pronunciation and overall Speaking band claims.
- These are pre-fix live observations. The updated deterministic route helper and contracts pass unit acceptance, but a post-update live-model conversation has not been run; do not infer that an LLM integration test has passed.

### Listening
- skills_index declares listening status PARTIAL_AUDIO_UNAVAILABLE, audio_available=false, audio_test_count=0.
- VOL01 index records missing audio assets; some tests also lack questions. Listening audio assessment remains content-blocked.

## 3. Implemented corrections
- Writing routing now binds Task 1 to WR-AUTH-T1-001 and Task 2 to WR-AUTH-T2-001.
- Speaking routing binds SP-AUTH-001 and exposes only the selected part_1, part_2 or part_3 content.
- The route resolver rejects task ID, part, path, source ID or malformed pinned-ref mismatches. External learner work is not silently attached to a default corpus prompt.
- QSET-AUTH-RD01 is explicitly catalogued as QUALITATIVE_SELF_CHECK_ONLY / TUTOR_AUTHORED_REFERENCE with objective_score_allowed=false.
- New objective Reading score validation rejects that task before opening the answer key, even if a synthetic fixture presents a fabricated verified key.
- New model_estimated numerical Writing/Speaking scores are rejected. Qualitative feedback and score:null remain supported; learner-supplied official results remain a separate evidence type.
- Encounter-only events no longer create an SRS state or due date. A separate targeted introduction is required after actual teaching/opt-in.
- Meaning recall and form recall are distinguished. A spelling error can be recorded as a separate error occurrence without downgrading a semantically correct meaning-recall observation.
- Independent productive lexical evidence requires production, a new context and no assistance.
- Study contract now specifies evidence-driven adaptive workload, no fixed new-word quotas, learner choice, mixed review, short-session prioritization, changed context after repeated forgetting and no quota carry-over.

## 4. Executed synthetic acceptance evidence
All tests use synthetic identities, fixtures and in-memory state. No production learner data or personal learner-state branch was used.

| Test area | Result | Evidence |
|---|---|---|
| Exact Writing Task 1/2 routing | PASS_SCOPED | Correct task IDs, paths and prompt metadata; mismatched IDs rejected |
| Exact Speaking Part 1/2/3 routing | PASS_SCOPED | Only selected part content returned; wrong task ID/ref rejected |
| External Writing submission | PASS_SCOPED | No default corpus task attached |
| Reading objective-score guard | PASS_SCOPED | QSET-AUTH-RD01 rejected before source/key reads, including forged verified fixture |
| Writing/Speaking numeric model estimates | PASS_SCOPED | model_estimated rejected; score:null accepted |
| BR-008 incidental Reading/Listening encounters | PASS_SCOPED | Encounter creates no SRS state; targeted introduction activates only after teaching |
| BR-010 self-declared known | PASS_SCOPED | Remains unscheduled until explicit opt-in represented by targeted introduction |
| BR-015 Vietnamese-to-English recall | PASS_SCOPED | Independent form_recall accepted; assisted recall rejected |
| BR-018 meaning vs spelling | PASS_SCOPED | Meaning recall retained at L2 while spelling error is recorded separately |
| BR-019 productive Writing/Speaking vocabulary | PASS_SCOPED | New-context independent production accepted; assistance or no new context rejected |
| Adaptive SRS response | PASS_SCOPED | Failure resets level/stage and schedules tomorrow; subsequent independent recall advances under policy |
| BR-088 mixed review | PASS_SCOPED | One priority stream includes error, grammar and lexical items; cursor resumes same ordered snapshot |
| Evidence-gated importance ranking | PARTIAL | Index uses importance only when evidence is present; source authenticity/IELTS frequency validation is not proven |
| Adaptive workload clauses | CONTRACT_ONLY | Contract assertions pass; live planner behavior for every workload scenario is not end-to-end tested |

## 5. Assessment contract disposition
- AS-01: PASS_SCOPED — submitted scope and intentional unknown answers are distinguished from unanswered/interrupted work.
- AS-02: PASS_SCOPED — assisted, independent recall, form recall, meaning recall and productive evidence constraints are covered by synthetic acceptance.
- AS-03: PASS_SCOPED at deterministic save boundary — authored Reading objective score and unsupported Writing/Speaking model bands are rejected. Earlier live “0/4” remains a pre-fix failure; post-update model response is not yet retested.
- AS-04: PASS_SCOPED — partial Reading submission does not unlock the complete multi-question key.
- ST-02: CONTENT_BLOCKED — actual Listening audio unavailable; question-only practice must not be reported as Listening assessment.
- ST-03: PASS_SCOPED at route resolver — exact Writing/Speaking task/part and source-ref matching tested. Live-model integration remains unverified.
- ST-04: PASS_SCOPED for shared priority ranking and cursor; full tutor-side adaptive review orchestration remains partial.
- ST-06: CONTRACT_ONLY — adaptive workload policy documented and contract-checked; not all branches have executable live-tutor evidence.
- RT-04: PARTIAL — the original live conversation showed excessive follow-up drift. New scope contract and deterministic routing are present, but no post-fix live-model retest was executed.

## 6. Business requirement disposition
The frozen FA06 trace is not modified. This report adds scoped evidence only:
- BR-008 PASS_SCOPED — incidental Reading/Listening encounter does not activate SRS; separate targeted teaching does.
- BR-010 PASS_SCOPED — self-declared-known is excluded until explicit opt-in.
- BR-015 PASS_SCOPED — independent Vietnamese-to-English form recall is L2 evidence.
- BR-018 PASS_SCOPED — semantic recall and spelling/form errors are separated.
- BR-019 PASS_SCOPED — independent new-context lexical production in Writing/Speaking is accepted; assisted/non-novel use is rejected.
- BR-085 PARTIAL — evidence presence gates importance ranking, but provenance and actual IELTS frequency/usefulness validation are not established.
- BR-088 PASS_SCOPED — mixed lexical/grammar/error ranking is exercised with pagination and no fixed domain ratio.
- BR-095 / BR-096 PARTIAL — no fixed quota is specified; adaptive quantity selection itself is not executable-tested.
- BR-098 PARTIAL — high-backlog reduction and learner choice are specified in contract, not live-tested.
- BR-100 PASS_SCOPED — actual prior conversation showed low independent recall leading to reduced new learning and focus on weaknesses.
- BR-101 PARTIAL — post-due choice is specified, not behaviorally exercised.
- BR-102 PARTIAL — 10–15 minute priority session rule is specified, not behaviorally exercised.
- BR-103 PARTIAL — changed exercise/context after repeated forgetting is specified, not behaviorally exercised.
- BR-104 PARTIAL — unmet-goal/no-quota-carry rule is specified, not behaviorally exercised.
- BR-105 PARTIAL — explicit workload adjustment/default preservation is specified, not behaviorally exercised.
- BR-117 PARTIAL — unsupported band inference is blocked; full skill-evidence progress reporting is not tested.
- BR-118 OPEN — no longitudinal learning/recall/recurrence/backlog/skill trend acceptance.
- BR-125 remains outside this Tutor/Assessment gate and is retained for the session-save/approval gate.

## 7. Remaining blockers and qualification decision
1. Listening assessment cannot pass until actual audio assets are available.
2. Run a bounded post-fix tutor integration check for exact Writing Task 2 and Speaking Part 1 routing, without extending the learner's requested scope or requiring a new learner answer.
3. Execute the adaptive workload branches (high backlog, post-due choice, short session, repeated forgetting, unmet goal and explicit workload change) in a real tutor integration harness; current evidence is contract-only for those branches.
4. Verify provenance for IELTS relevance/frequency ranking and add longitudinal trend acceptance before closing BR-085/118.
5. Keep all score and answer-key restrictions active; no unsupported numeric band or objective Reading score.

Q02 remains PARTIAL / NOT QUALIFIED. This is not a production cutover decision.

## 8. Preservation
- Synthetic runtime main changed only in agent-runtime/contracts/study.md, assess.md, evidence.md, router.json and assessment.json.
- Synthetic learning-content remains 60c562fd852214c3af42808ba1151364eaa44494.
- Synthetic learning-state remains 6a5556ef198a0a4111d4c7792d14ce5c6cd58fc7, revision 0, sequence 0.
- No personal learner session opened; no learning events or receipts created.
- No F10/F11, production, Supabase or legacy MCP access.
- No F12 cutover authorized.
