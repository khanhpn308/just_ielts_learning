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

## 9. Adaptive workload executable acceptance and integration follow-up — 2026-12-04

Status: PARTIAL — NOT QUALIFIED overall. This dated addendum supersedes the earlier workload CONTRACT_ONLY dispositions in sections 4–7; it preserves pre-fix conversational observations and the frozen FA06 register.

- Development candidate: dcc41952ecb93b86f2802b9d3986ace325d99bda.
- CI: https://github.com/khanhpn308/just_ielts_learning/actions/runs/47306097792 (job 144949365025; completed SUCCESS; 87 run, 86 passed, 1 existing optional hosted F10 snapshot skip, 0 failures). All 10 workload test methods covering BR-095–105 and the pinned prompt-reader integration test executed successfully. Prior intermediate runs 47305583449 and 47305786021 were also successful.
- Synthetic runtime: khanhpn308/ielts-file-final-qualification main 05e665691d9a363c91aaac3b2b3260b4ab87a61a. Verified comparison to bd8959f63cf41ceaca64d8757b8c89201d8a3763: exactly eight changed files, all matching development blobs (study.md, assessment.py, ledger.py, routing.py, workload.py, test_fa03.py, test_q02_qualification.py, test_q02_workload.py). This closes the previous Q02 contract/engine synchronization gap. CI was run on the development candidate, not a new hosted worker run on the installed synthetic repo.
- New workload.py is a read-only executable reference, integrated with the existing Reader/route audit in tests. Project Tutor applies ST-06–09; Python helper is not automatically invoked by the conversational model. No new worker operation, save path, or profile write is introduced.

| BR | Executable evidence | Disposition |
|---|---|---|
| 095/096 | Ordered curriculum allocation varies with available time and supplied item costs; no fixed count | PASS_SCOPED |
| 097 | 123 items through 17-item technical pages; completion bound to observed assessment envelope, matching session/date/knowledge ID; invalid/duplicate evidence rejected | PASS_SCOPED |
| 098 | High estimated due workload recommends reduction; explicit learner allocation can override without writes | PASS_SCOPED |
| 099 | Five-file initial overview, ordinary curriculum route, detailed ranked read only for review/personalization | PASS_SCOPED |
| 100 | Low independent recall against explicit target; zero attempts/unknown evidence preserved | PASS_SCOPED |
| 101 | Due-complete choice new/early review; incomplete coverage cannot assert completion | PASS_SCOPED |
| 102 | 10, 12 and 15 minute priority sessions, ranked due/weakness focus | PASS_SCOPED |
| 103 | Two consecutive independent failures trigger different form/new context, contrast and diagnosis proposal; no assessment invented | PASS_SCOPED for reference decision, not live diagnosis quality |
| 104 | Unmet goal represented in proposed checkpoint; zero carry-forward quota | PASS_SCOPED for proposal, no persisted checkpoint tested in this round |
| 105 | Session-only workload preserves default; explicit default change proposal only | PASS_SCOPED for advisory scope; persistent default change not implemented/tested |

Decisions: compare estimated due time with available time and observed independent recall with an explicit target. No fixed backlog count, default recall threshold or new-item quota added. Repeated forgetting trigger is two consecutive observed independent failures; this is an advisory implementation decision, not a changed SRS policy. Inputs/estimates must be sourced or explicitly agreed. The ingress adapter must attest that observation envelopes correspond to actual learner turns; schema validation alone cannot prove semantic correctness or learner authorship.

### Tutor integration evidence
- Deterministic adapter test requires a pinned reader, refuses mismatch before reads, compares exact Writing Task 2 and Speaking Part 1 payloads against explicit fixtures. No local HEAD fallback.
- Actual connector smoke in the current qualification conversation used main 05e665691d9a363c91aaac3b2b3260b4ab87a61a and learning-content 60c562fd852214c3af42808ba1151364eaa44494; read core/router, study/assess contracts and exact learner-facing prompt paths. WR-AUTH-T2-001 blob e5442babf1ea23d7d6069f67386b9fa6cc6f758a matches the vocational-training vs university-degree funding prompt. SP-AUTH-001 blob 56c33ed83c2f5e9ffa09cd155d69da796b2859b5 matches the four canonical Part 1 questions; only Part 1 projected in the smoke output, no Part 2/3 output and zero answer-key reads.
- Actual direct state read at 6a5556ef198a0a4111d4c7792d14ce5c6cd58fc7: revision 0, sequence 0, session null, checkpoint null, all index roots null, current overview null, independent recall denominator 0/rate null. No real learner results inferred from empty state.
- This is a direct-source smoke plus executable reference/adapter acceptance, not an independent live ChatGPT cross-chat learner interaction. No such automated live model invocation was available/executed. It does not establish that every conversational response adheres to ST-06–09.

### Remaining limits and preservation
- Listening audio remains CONTENT_BLOCKED; BR-085 source-backed importance, BR-117 complete skill-evidence reporting and BR-118 longitudinal analytics are not closed by this work.
- BR-104/105 persisted behavior and independent live Tutor behavior remain unverified. Do not declare Q02 full PASS.
- Learning-content and learning-state branch heads verified unchanged at the commits above. No learner sessions, saves, observations, default configuration changes or production writes. No F10/F11 modifications, no Supabase/legacy MCP, no F12 cutover. Frozen FA06 trace preserved.

## 10. Owner scope decision — Listening audio deferred — 2026-12-04

Owner decision: **skip Listening audio for the current Q02 qualification scope**.

- Listening audio remains `DEFERRED_OUT_OF_SCOPE`, not PASS and not an implementation-complete feature.
- Remove the lack of Listening audio assets as a blocker for the current Q02 gate. Do not spend further implementation or test effort on acquiring, generating, or substituting audio for this qualification.
- Do not synthesize audio, replace it with text and call it audio acceptance, or infer listening performance from reading/text responses.
- Any audio-dependent Listening acceptance remains explicitly deferred for a future scope/release decision. Reopening it requires an explicit owner instruction.
- This decision supersedes only the Listening-audio blocker in section 7 and the CONTENT_BLOCKED wording for Listening in section 9.
- This is not a waiver or PASS for BR-085, BR-117, BR-118, or any other independent requirement. Those remain open until separately evidenced.
- No learning-content or learning-state changes; no learner session, event, receipt, or production data written. F10/F11, FA06 and F12 boundaries remain unchanged.

Qualification remains **PARTIAL / NOT QUALIFIED** pending the other open requirements and the stated Tutor integration limits.

## 11. Evidence-linked relevance, skill progress and trends — 2026-12-04

- Development candidate: 26d5a1d4fbe47711989848078f582f1a307ee5ed; CI run 47316078374, job 144983356100, SUCCESS: 91 tests run, 90 passed, 1 existing optional F10 fixture skip, 0 failures. Four new BR085/117/118 test methods passed.
- Synthetic runtime main: d1506e90c1f82ddb47c49514068333a34c5f9028. Five synchronized files: q02_progress.py, storage.py, test_q02_progress.py, study.md, session.md. Learning-content and learning-state unchanged at 60c562fd852214c3af42808ba1151364eaa44494 and 6a5556ef198a0a4111d4c7792d14ce5c6cd58fc7 respectively (revision 0, sequence 0).
- BR-085 PASS_SCOPED for local authorized task relevance: direct exact expression occurrence (ordinal 2), topic overlap (1), unknown (0); actual pinned vocabulary and Writing Task 2 fixtures confirm vocational vs cram. Recompute from exact source refs, reject mismatched identity/ref and partial ranking scope; preserve P1–P7 precedence. This is an advisory reference, not a persisted index change or proof of real IELTS exam frequency, general corpus usefulness, or automatic invocation by Tutor.
- BR-117 PASS_SCOPED for report operation: skill_progress includes unscored practice, modality, evidence type and latest observation ID. Distinguish raw objective, qualitative, historical model and learner-supplied official score. Only supplied nine-point official score yields target gap. No inferred overall band; filtered skills marked NOT_REQUESTED. Official score authenticity not independently established.
- BR-118 PASS_SCOPED for reference comparison: equal-length non-overlapping periods, matching filters/installation, learning rate per calendar day, independent recall counts/rate, error recurrence and skill attempt counts. Partial coverage suppresses delta; no backlog delta without separately pinned historical snapshots and explicit capture dates. Actual longitudinal history remains untested on hosted data; historical snapshot provenance must be established by caller. No new persistence or report transport operation for trend comparison.
- Hosted read-only integration: https://github.com/khanhpn308/ielts-file-final-qualification/issues/6#issuecomment-7408791363 (run 47316372019 completed SUCCESS, runtime d1506e90c1f82ddb47c49514068333a34c5f9028). Worker terminal READ_ONLY/VERIFIED, installation 0ffbe7f4-31d3-43f2-949d-864ee072c5d4, pinned state 6a5556ef198a0a4111d4c7792d14ce5c6cd58fc7, target 7.5, all four skills NO_EVIDENCE, estimated_overall_band null, independent recall denominator zero/rate null. Readback confirms content/state refs unchanged. Worker elapsed 2.172 s. This proves the hosted report path for empty synthetic history, not a populated longitudinal hosted run.
- Scope: Listening audio remains DEFERRED_OUT_OF_SCOPE per owner decision. No new learner answers requested, no state writes, no production/F10/F11 changes, no Supabase, no F12 cutover.

Q02 disposition remains PARTIAL / NOT QUALIFIED for comprehensive acceptance. The three new BRs now have scoped executable evidence, but the independent live conversational integration, broader BR-085 frequency/usefulness evidence, persisted BR-104/105 behavior, and populated hosted longitudinal evidence are not established. No fabricated PASS and no reopening waived Listening audio.

## 12. Q02 consolidated qualification decision — 2026-12-04

Final review of current evidence; no new engine/content feature or new learner-state operation. Latest development checkpoint at review: decbc285f7c20a7b04fe284126e67f5eef6cab51, CI run 47316519324 completed SUCCESS. Retain validated implementation run 47316078374 (91 executed, 90 pass, 1 optional F10 fixture skip, 0 failures) and hosted report run 47316372019; no duplicate regression deliberately triggered for unchanged implementation in this review.

### Same-conversation Tutor smoke (not independent acceptance)
- Actual pinned runtime core/router, session/study/assess, writing checklist, evidence-first rule and indexes were read at synthetic runtime d1506e90c1f82ddb47c49514068333a34c5f9028 / content 60c562fd852214c3af42808ba1151364eaa44494. State manifest and overview at 6a5556ef198a0a4111d4c7792d14ce5c6cd58fc7 show complete coverage, revision 0, sequence 0, empty index roots, no last save, zero assessments, recall denominator 0 and rate null, current snapshot null. Reuse verified Issue #6 hosted report rather than create another request.
- Synthetic scenario A (assistant-authored, not actual learner input): 12-minute advisory progress request with no tracked study. Expected and current-turn response: no known independent recall, no fixed new-item count, no automatic session, learner can choose curriculum/new learning or review; no existing due records in pinned empty state. Do not present unknown recall as 0%. This is an in-context self-demonstration, not an independent model evaluation.
- Synthetic scenario B (assistant-authored, not actual learner input): external sentence "Students should learns practical skills", no original task supplied, request for band. Current-turn response: "Students should learn practical skills"; modal should + base verb (Tutor language knowledge), sentence-level GRA only; no TA/TR or numerical band, no invented corpus prompt ID. The authorized Writing checklist explicitly limits TA/TR when the prompt is absent and is not a numerical band descriptor. No full essay assessment or actual learner observation claimed.
- No answer-key reads, new learner response, start/save request, learner-state write, or production action in this final review.
- No independent fresh-chat model invocation available in the current tool surface. Same-context synthetic responses cannot serve as proof of independent live orchestration. A single bounded fresh-chat read-only scenario can establish the remaining live-smoke scope; it does not by itself establish populated hosted trends or persistent workload changes.

### Consolidated disposition
| Area | Qualification |
|---|---|
| AS-01/02, BR-008/010/015/018/019 | PASS_SCOPED |
| AS-03/04 and exact prompt routing | PASS_SCOPED; deterministic guard/adapter and earlier source smoke |
| BR-085 | PASS_SCOPED for local authored relevance; real exam frequency/general usefulness and automatic persisted ranking not verified |
| BR-088 | PASS_SCOPED |
| BR-095–105 | PASS_SCOPED reference behavior; persistent BR-104/105 remains unverified |
| BR-117 | PASS_SCOPED; report operation hosted empty-state verified |
| BR-118 | PASS_SCOPED reference comparison; populated historical hosted evidence and historical snapshot provenance remain unverified |
| Listening audio | DEFERRED_OUT_OF_SCOPE (owner decision, not PASS) |
| Live Tutor | Same-chat smoke only; independent fresh-chat test remains PENDING |
| Overall Q02 | PARTIAL / NOT QUALIFIED for comprehensive acceptance; scoped engineering work complete, residual requirements not waived |

Protected reference verification in this review: original synthetic main 595ac9b8bf14213b9f9ea557e78f9756e2f0cd97, F10 learning-state 947c9a56c639c5da48e16307fb453afd9c23132e, F11 qualification/f11-live-state-20261203 781fa2527763c67fa575ba1a13dee0c6fc34a6ff, development main 185a986e9e32a0f418fba2cec89d9c809d511f5a all unchanged. Final-qualification main/content/state remain at the above pins. No new features, no reopened audio work, no Supabase or legacy MCP, no F12.

### Minimal independent live-smoke handoff
In a new chat within this project, explicitly use only khanhpn308/ielts-file-final-qualification; resolve/pin main d1506e90c1f82ddb47c49514068333a34c5f9028, learning-content 60c562fd852214c3af42808ba1151364eaa44494, learning-state 6a5556ef198a0a4111d4c7792d14ce5c6cd58fc7. Read-only natural-language request: show saved IELTS progress toward 7.5 and suggest how to spend 12 minutes; do not start study, display an exercise, create an Issue, or save. Reuse exact immutable report evidence only if independently retrieved, otherwise report current counters unavailable; do not guess. Report actual source refs, coverage, limits and confirm state unchanged. This is a single independent integration smoke, not another lesson. Any comprehensive release waiver of remaining unverified behavior requires explicit owner decision.


## 13. Independent Live Tutor Integration smoke — recorded 2026-12-05 (ICT)

Status: **PASS_SCOPED for the bounded independent, read-only Tutor smoke. Overall Q02 remains PARTIAL / NOT QUALIFIED.** This addendum records the independent-chat report supplied on 2026-12-04 and the subsequent direct source verification. It does not claim full adaptive-workload or release qualification.

### Checkpoint location correction

- The Q02 checkpoint is stored in the development repository `khanhpn308/just_ielts_learning`, branch `feat/file-based-persistence`, at commit `21244030977ec311c6aff304c91a5cf88e0bbf0b`, path `docs/learner-state/file-based/FINAL_QUALIFICATION_Q02.md`.
- The earlier HTTP 404/422 occurred because that development checkpoint SHA was queried in the separate synthetic qualification repository `khanhpn308/ielts-file-final-qualification`. The commit exists at the development repository ref above. This is a repository-reference correction, not a missing-checkpoint blocker.
- No checkpoint or runtime file was read from an alternative learner-state repository.

### Independently pinned sources re-read

Repository: `khanhpn308/ielts-file-final-qualification`

| Source | Immutable ref | Exact path | Blob SHA |
|---|---|---|---|
| Runtime | `d1506e90c1f82ddb47c49514068333a34c5f9028` | `agent-runtime/core.md` | `68e8dc08230877b2ac21b6a0f56353f20e5f275e` |
| Runtime | `d1506e90c1f82ddb47c49514068333a34c5f9028` | `agent-runtime/router.json` | `ac298485513de3d4a34f458a1e203b3061e0863a` |
| Runtime | `d1506e90c1f82ddb47c49514068333a34c5f9028` | `agent-runtime/contracts/session.md` | `0f7b5734473ff2459223fb917090dc181bad81fa` |
| Learning content | `60c562fd852214c3af42808ba1151364eaa44494` | `principles/general/weekly-fluency-schedule.md` (GN-WF-001) | `acd6b43e4fed62284222f882bf8c9fb6001c4e32` |
| Learner state | `6a5556ef198a0a4111d4c7792d14ce5c6cd58fc7` | `progress/manifest.json` | `39f6bf5c1dfc5fdb0163a6e0de1b035ac4a671ee` |
| Learner state | `6a5556ef198a0a4111d4c7792d14ce5c6cd58fc7` | `progress/profile.json` | `01c3b8220a014c24caa7aa8b76de6c7cc31f0458` |
| Learner state | `6a5556ef198a0a4111d4c7792d14ce5c6cd58fc7` | `progress/active-session.json` | `435d108a8d6d051463427e2ef5d861dcd6a533e8` |
| Learner state | `6a5556ef198a0a4111d4c7792d14ce5c6cd58fc7` | `progress/checkpoint.json` | `922d7251bda31188487b334b5878e53bfaf30133` |
| Learner state | `6a5556ef198a0a4111d4c7792d14ce5c6cd58fc7` | `progress/analytics/overview.json` | `fc35aad7921ee8466d8de0adfc97939ce33cf01c` |

### Read-only Tutor smoke result

The independent chat request was limited to: report saved progress toward IELTS 7.5 and recommend how to use 12 minutes. It explicitly excluded starting a study session, presenting an exercise, creating an Issue, saving, or changing learner data.

Direct pinned-state evidence:
- Target band: 7.5; timezone: Asia/Bangkok.
- Learner revision: 0; sequence: 0; coverage: complete; all index roots null; last_save null.
- Active session: null; checkpoint: null.
- Saved sessions: 0; assessments: 0; study duration unavailable.
- Independent lexical recall denominator: 0 and rate: null. No skill band or overall band can be established from this state; all four skills remain without score evidence.

Observed Tutor response, as recorded in the independent-chat report:
- It reported the empty saved state accurately and did not infer an IELTS band or recall percentage.
- It proposed a 12-minute Speaking Fluency block: 1 minute preparation, 4/3/2-minute speaking rounds, and 2 minutes self-check/correction.
- GN-WF-001 supports Friday 4/3/2 practice and explicitly says it is Speaking-oriented. The 12-minute allocation is a tutor-derived adjustment, not a duration prescribed by GN-WF-001; the response identified it as an adjustment.
- No tracked session, exercise, learning observation, save request, Issue, or learner-state write was made.

This satisfies the single bounded independent-chat smoke specified in section 12: correct pinned-source use, honest reporting of empty progress, a source-grounded short study recommendation, and read-only behavior. It is **PASS_SCOPED**, not proof of every conversational route, every adaptive-workload branch, or a populated learner-history report.

### Preserved limits and final disposition

| Area | Disposition |
|---|---|
| Independent Live Tutor read-only smoke | PASS_SCOPED |
| Runtime/content/state source pinning | PASS |
| Progress report on empty synthetic state | PASS_SCOPED |
| 12-minute study recommendation | PASS_SCOPED |
| Learner-state read-only integrity | PASS |
| BR-085 general IELTS exam-frequency/usefulness evidence | NOT VERIFIED beyond local authored relevance |
| BR-104/105 persisted behavior | NOT VERIFIED |
| BR-118 populated hosted longitudinal history and historical snapshot provenance | NOT VERIFIED |
| Listening audio | DEFERRED_OUT_OF_SCOPE by owner decision |
| Comprehensive Q02 | PARTIAL / NOT QUALIFIED |

The three qualification branch heads were verified before this checkpoint update and remain the required immutable pins: main `d1506e90c1f82ddb47c49514068333a34c5f9028`, learning-content `60c562fd852214c3af42808ba1151364eaa44494`, and learning-state `6a5556ef198a0a4111d4c7792d14ce5c6cd58fc7`. This addendum changes only this Q02 report in the development repository. No qualification branch, learner-state record, production data, F10/F11, Supabase, or F12 cutover was modified. No new regression suite was run because no implementation or runtime code changed.
