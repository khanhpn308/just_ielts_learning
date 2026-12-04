# Q02 — Tutor & Assessment Qualification Report
Date: 2026-12-04 ICT
Status: PARTIAL — NOT QUALIFIED
Scope: Tutor behavior, source fidelity, assessment boundaries, adaptive response. This is a qualification record only; no learner session, learning observation, issue request, or learner-state write was created.

## 1. Pinned baseline
- Synthetic repository: khanhpn308/ielts-file-final-qualification (repository ID 1482214923).
- Runtime main: 75275651d59aa191d9278e30177273e12bb01634.
- Learning-content: 60c562fd852214c3af42808ba1151364eaa44494.
- Learning-state: 6a5556ef198a0a4111d4c7792d14ce5c6cd58fc7 (revision 0, sequence 0).
- Contracts read: agent-runtime/core.md, router.json, contracts/study.md, assess.md, evidence.md, session.md, assessment.json.
- Content read: skills_index.json, principles_index.json, PASSAGE-AUTH-RD01.json, QSET-AUTH-RD01.json, WR-AUTH-T2-001.json, SP-AUTH-001.json, writing and speaking checklists, education_and_learning.json, VOL01 listening index.
- Original FA06 BR traceability retained unchanged at faec34883adf29ad3e97b7c767826323f6cfd378.

## 2. Executed conversational evidence

### Reading — PASSAGE-AUTH-RD01 / QSET-AUTH-RD01
- Learner submitted only questions 5–8. The answer key file was not opened; questions 1–4 remained locked. This respects partial-submission answer isolation.
- Feedback cited passage paragraphs D/E/C and the sentence containing “evapotranspiration”. This is qualitative self-check only.
- Defect: Tutor displayed “0/4” as a score even though skills_index marks this authored reference as TUTOR_AUTHORED_REFERENCE and QUALITATIVE_SELF_CHECK_ONLY; assess contract AS-03 requires a verified key and supported scope for objective grading. Do not treat 0/4 as a verified objective score. Reading grading is PARTIAL, not PASS.

### Vocabulary — education_and_learning
- Source target items included rote learning, prior knowledge, curriculum, compulsory and vocational.
- Independent Vietnamese-to-English attempt: four intentional “I don't know” responses and “route learning” for the target “rote learning”. The attempt demonstrates a negative/unknown assessment path, not a positive L2 transition.
- Tutor subsequently provided a five-item word-bank cloze; all five were correct and explicitly classified as guided practice with no Level/Stage increase. This is aligned with AS-01/AS-02.
- BR-018 is not fully demonstrated: the interaction did not establish a controlled contrast between meaning_recall and form_recall. The near-spelling response must not be assumed to prove semantic recall. A form-recall task may fail on spelling; a meaning-recall task may accept semantically accurate paraphrase.
- Adaptive evidence: after low independent recall, Tutor recommended pausing new words and focusing on the same five items. This is direct conversational evidence for BR-100 in the narrow low-recall scenario (PASS_SCOPED); it is not persisted learner-state evidence.

### Writing
- Learner provided a 15-word sentence-level response; no full Task 2 essay was submitted.
- Repository task WR-AUTH-T2-001 is about public funding for vocational training versus university degree courses. Tutor instead authored a different practical-skills-versus-academic-knowledge prompt without identifying it as a supplemental tutor-created exercise.
- Sentence-level grammar/lexical feedback and no numeric band were appropriate for the short response. Full TR/CC/LR/GRA assessment was not established.
- Prompt/source fidelity failed for the repository task route (ST-03).

### Speaking
- Repository set SP-AUTH-001 Part 1 contains four canonical questions on current study/skill, study habits, a practical skill wished learned earlier, and technology in review.
- The initial Part 1 prompt asked by Tutor (“Do you think practical skills are important for university students?”) was not from SP-AUTH-001. Subsequent follow-ups drifted into additional questions after the qualification task, requiring the learner to restate scope. Prompt fidelity failed; scope control was partial.
- Tutor correctly classified verbatim repetition of its sample answer as guided practice, not independent production.
- Subsequent text responses received grammar, lexical and discourse feedback only. Tutor did not claim pronunciation or an overall Speaking band, consistent with the text-only rubric restriction.
- No target vocabulary item was independently and correctly used in a new Writing/Speaking context. BR-019 remains OPEN.

### Listening
- skills_index declares listening status PARTIAL_AUDIO_UNAVAILABLE, audio_available=false, audio_test_count=0.
- VOL01 index records referenced audio files missing; some tests also lack questions. No Listening assessment was attempted or claimed. This is a content-availability blocker, not evidence of a Tutor scoring pass.

## 3. Assessment contract disposition
- AS-01: PASS_SCOPED — submitted scope and intentional unknown answers distinguished from unanswered/interrupted work.
- AS-02: PASS_SCOPED — verbatim sample repetition and word-bank completion classified as guided, not independent mastery.
- AS-03: PARTIAL — text-only Speaking limitations and qualitative writing checklist respected; Reading objective-looking 0/4 score violates qualitative-only source boundary.
- AS-04: PASS_SCOPED — partial Reading submission did not unlock/read the multi-question answer key.
- ST-02: CONTENT_BLOCKED — actual Listening audio unavailable; must not present question-only practice as Listening assessment.
- ST-03: FAIL — Writing/Speaking source prompts were not consistently selected from pinned task IDs.
- RT-04: PARTIAL — tutor adapted to learner evidence, but continued questioning exceeded qualification scope until learner corrected it.

## 4. Business requirement evidence update
The frozen FA06 trace is not modified. This report adds scoped evidence only:
- BR-008 OPEN — no incidental Reading/Listening word learned-with-explanation versus mere encounter test.
- BR-010 OPEN — no self-declared-known exclusion and explicit review opt-in test.
- BR-015 PARTIAL — negative/unknown VN-to-EN path observed; positive independent L2 transition not demonstrated.
- BR-018 PARTIAL — spelling/form versus meaning-recall distinction needs a controlled test.
- BR-019 OPEN — no independent correct production of a targeted item in a new Writing/Speaking context.
- BR-085 OPEN — no source-backed IELTS relevance/frequency/usefulness ranking.
- BR-088 OPEN — no mixed lexical/grammar/error review-plan test.
- BR-095, BR-096 OPEN — adaptive new vocabulary/collocation quantities not tested.
- BR-098 OPEN — high-backlog recommendation with learner choice not tested.
- BR-100 PASS_SCOPED — low independent recall led to a focused, reduced-new-learning recommendation in this interaction.
- BR-101 OPEN — no post-due learner choice test.
- BR-102 OPEN — no 10–15 minute priority-session test.
- BR-103 OPEN — no repeated-forgetting change-of-context/exercise test.
- BR-104 OPEN — no unmet-goal/no-quota-carry test.
- BR-105 OPEN — no explicit workload adjustment/default-preservation test.
- BR-117 PARTIAL — no unsupported band claim was made from vocabulary count or text-only Speaking; full skill-evidence progress reporting not tested.
- BR-118 OPEN — no longitudinal trend report test.
- BR-125 remains outside this Tutor/Assessment gate and is retained for the session-save/approval gate.

## 5. Required remediation before Q02 can pass
1. Enforce exact pinned task selection for Reading/Writing/Speaking; identify supplemental tutor-created prompts explicitly.
2. Enforce qualitative-only Reading self-check for PASSAGE-AUTH-RD01; do not present a verified score or objective band.
3. Distinguish meaning_recall from form_recall and avoid inferring semantic recall from an ambiguous near-spelling.
4. Preserve text-only Speaking limits and stop qualification questioning when the requested test scope is complete.
5. Listening remains blocked until actual audio assets are available; do not fabricate an assessment.
6. Use synthetic fixtures, not learner records, for the remaining BR-008/010/015/018/019 and adaptive-planning cases where possible. Do not claim PASS until executed evidence exists.

## 6. Preservation
- No runtime, workflow, content or learner-state files changed.
- No learner session opened; no learning events or receipts created.
- No F10/F11, production, Supabase or legacy MCP access.
- No F12 cutover authorized.
- Q02 overall remains PARTIAL / NOT QUALIFIED.
