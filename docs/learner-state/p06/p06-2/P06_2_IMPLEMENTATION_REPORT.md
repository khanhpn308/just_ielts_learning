# P06.2 implementation report

## Baseline and scope

The review branch is `feat/v2-learner-state-p06-2`, based directly on origin P06.1 `4a0d3bc83f2e1b67a5a9bf9873e4b36fad10cdc9`. P05 `59fa5948920dac855f25ff163de3a337e524074b` is its parent. Stable main `185a986e9e32a0f418fba2cec89d9c809d511f5a` and preserved S1 `6bd75ca0be0f398f164dc611db8d19880ce507e4` matched origin. All 16 historical P03 artifact hashes matched. P00 archive SHA-256 is `35602aa739c954b506ec084ab01b68735d8a4f51bd6c00c3863d5ac618270b0e`.

The isolated reference layer has no deployment wiring, listener, save transport or administrative access. The only existing tracked file changed is the MCP integration test, which has an opt-in hook. The release corpus, current Tutor and adapters, approved policy, archives, schemas, dependencies and migrations retain their previous versions.

## Artifact inventory

| Path | Role |
| --- | --- |
| `tutor/p06-2/intent-registry.v1.json` | Versioned intents, bilingual examples and available read operations |
| `tutor/p06-2/routing.py` | Proposal handling, exact selection and bounded intent dispatch |
| `tutor/p06-2/retrieval.py` | P06.1 validation, selective reads and cursor refresh |
| `tutor/p06-2/corpus.py` | Pinned source lookup and eligible feedback projection |
| `tutor/p06-2/feedback.py` | Evidence transitions and feedback release scope |
| `tutor/p06-2/routing-fixtures.v1.json` | Deterministic natural-language fixtures |
| `tutor/p06-2/conformance.py` | Deterministic and negative tests |
| `tutor/p06-2/integration.py` | Live P06.2 checks and dedicated synthetic lifecycle fixture |
| `tutor/p06-2/run.sh` | Local deterministic and MCP test runner |
| `supabase/tests/p06_1_mcp.py` | Opt-in hook in the disposable P06.1 lab |
| `SHARED_TUTOR_ROUTING_CONTRACT.md` | Adapter contract, snapshot handling and legacy discrepancies |
| `INTENT_AND_OPERATION_MATRIX.md` | Scope, fields, operation order and result interpretation |
| `SESSION_SELECTION_AND_RESUME_CONTRACT.md` | D14 identity, selection and lifecycle returns |
| `PEDAGOGICAL_FEEDBACK_BOUNDARY.md` | Exercise states, evidence and client visibility limits |
| `ROUTING_AND_INTEGRATION_TEST_REPORT.md` | Reproduction, test results and failure investigation |
| `P06_2_IMPLEMENTATION_REPORT.md` | Scope, acceptance and handoff |

## Initial acceptance record

| Gate | Review result |
| --- | --- |
| A. Bounded dispatch | Pass. Deterministic intent fixtures, source selection, and actual scope-limited profile, summaries, vocabulary, errors and receipt reads. |
| B. Exact sessions | Pass after fixture remediation. Independent P05 checkpoint and revision, exact UUID, opposing skill and owner, verified topic binding, candidate ambiguity and closed unfinished work. |
| C. Feedback boundaries | Initially recorded as pass. P06.3 baseline verification subsequently failed this gate. See the R2 disposition below. |
| D. Cursor recovery | Pass. Actual stale cursor replacement and deterministic invalid-cursor, mismatched revision and incomplete page cases. |
| E. Save proposals | Pass. Preview-only fields, quoted-action rejection and no-save operation absence. No Tutor mutation across either read-integrity window. |
| F. Existing behavior | Pass. Fresh P06.1 protocol and denial regression. P01–P05 evidence is retained, including the original P03–P05 replay and scale rerun. |

See the [test report](ROUTING_AND_INTEGRATION_TEST_REPORT.md) for commands, exit statuses and limits.

## R2 answer-release remediation

The starting P06.2 branch and its remote both resolved to `9bce21aa60f9574226b1331d8df36756392a0c52`. The tracked working tree was clean. P06.3's local baseline log reported one key for "Thank you." with a model solution proposal and zero with no proposal. The independent replay traced that result through `classify()`, `route_turn()`, `Corpus.feedback()`, the S04 feedback index, and the per-slot answer file.

The classifier accepted the proposal's `REQUEST_SOLUTIONS` name and scope. The corpus treated those item IDs or numbers as an explicit request and opened the key without learner intent or a submission. This affected both S04 and authored Reading keys, including the direct feedback call. The submission side also accepted caller-supplied origin flags without a current-turn binding. Listening, Writing, Speaking and vocabulary had no equivalent key or model release in feedback. Vocabulary teaching and recap were a separate route to target-bearing records during recall.

The corpus now resolves solution scope directly from the actual learner message and captured exercise. Attempted scope comes from a same-turn observation whose responses match that exercise. The two routes use their own eligible slots. Direct calls with a routing candidate or an unbound response fail closed. Per-slot Reading files open only within the eligible scope. The authored Reading key opens only for authorized coverage of its entire question set. Active independent recall blocks target-bearing teaching and recap dispatch until the adapter switches context. [Feedback boundary](PEDAGOGICAL_FEEDBACK_BOUNDARY.md)

### Fresh acceptance gates

| Gate | R2 disposition and evidence |
| --- | --- |
| A. Bounded dispatch | Pass. Bilingual fixtures, canonical intent coverage, method/source selection and scoped MCP reads. |
| B. Exact sessions | Pass. Independently checked paused checkpoint, opposing owner/skill, revision-bound topic selection, ambiguity and closed continuation. |
| C. Feedback boundaries | Pass for the isolated P06.2 reference layer. The reproduced inputs now open zero answer files. Bilingual explicit requests open only the requested files. Tests cover fabricated evidence, direct calls, replay, source/slot scope, paired and combined keys, qualitative feedback and real MCP checkpoint injection. |
| D. Cursor recovery | Pass. Live stale cursor replacement and deterministic invalid and incomplete page cases. |
| E. Save proposals | Pass. Save preview, no-save and quoted actions retain their original behavior. Both owners and all 18 relation hashes passed the read-integrity checks. |
| F. Existing behavior | Pass. Combined live run exercised P06.1 protocol, access and failure cases. Fresh P03–P05 replay, correctness and scale regression also passed. |

### R2 requirement traceability

| Requirement | Implementation | Evidence |
| --- | --- | --- |
| Reproduce and constrain proposal routing | `routing.py`, including feedback dispatch and recall routing | Committed baseline trace, bilingual adversarial routing tests and live Gate C replay |
| Establish learner request, submission and active scope independently | `feedback.py` turn and response binding, full-clause request matching and assessment transition | Explicit EN/VI requests, stale or fabricated submissions and conflicting proposals |
| Enforce before access | `corpus.py` scoped feedback and file selection | Observed path access for ordinary, direct, scoped, paired and combined-key cases |
| Keep other skills and instructional modes supported | `corpus.py` exercise metadata and rubric selection, `routing.py` recall guard | Listening, Writing, Speaking, vocabulary and teaching controls |
| Treat retrieved data as data | `integration.py` actual MCP checkpoint with a reveal instruction | Follow-up denied before corpus access and post-close history verified |
| Preserve prior behavior and scan the checkpoint | P06.2 runner and inherited P06.1/P05 suites | Fresh gates, regression and scan results in the [test report](ROUTING_AND_INTEGRATION_TEST_REPORT.md) |

## Follow-on dependencies

P06.3 needs independently verified source identity and scope, actual learner-origin observations, stable observation IDs, evidence modality and a trusted issuer with replayable provenance. P06.4 and P06.5 own the scoped authorization, stable batch/event IDs, submission, receipt verification and recovery work. New lineage for closed continuation and live assessment visibility still require their respective contracts.

Retain `P02_1B_BLOCKED`, `S1_BLOCKED` and `WAIT_FOR_UPSTREAM`. AC-11 and AC-15 remain open. Hosted OAuth, verified retention and accuracy, IELTS band estimates, automated error resolution and production saves remain unavailable. [P06 dependency record](../p06-1/P06_INTEGRATION_DEPENDENCIES.md) · [P00 acceptance criteria](../../ACCEPTANCE_CRITERIA.md)

## R3 complete pedagogical boundary

P06.3 overturned the R2 Gate C disposition by reproducing a recall target leak through manual save. R2 had blocked selected route categories. Proposals could still reach exact session retrieval and return the target in the preview. Candidate and terminal selection paths could also propagate raw checkpoint data. This affected both the Tutor result and any observer of the original tool response. [Reproduction, complete data-flow inventory and intent-by-state coverage](ROUTING_AND_INTEGRATION_TEST_REPORT.md#r3-reproduction-and-data-flow)

The dispatch gate defaults to withholding retrieval for active, unverified and mismatched assessment context. Its enumerated exceptions are scoped R2 feedback and zero-read handling for actual save-related actions. Feedback derives authorization from the actual request or same-turn observed response. The gate removes model-proposed scope before protected dispatch. It checks assessment state before any default read, profile lookup, corpus resolution, session discovery or checkpoint retrieval. Unknown route categories fail closed. Session and vocabulary helpers also require clear context.

Save, end and pause requests during assessment return `PROPOSAL_DEFERRED`. No-save returns `END_WITHOUT_SAVE_PENDING`. Auto-save configuration returns the requested boolean as an unauthorized proposal. The actions leave the captured exercise and observations in adapter-owned state. A verified clear context allows session resolution for regular preparation. The preview is limited to fixed status, lifecycle and validated revisions. Ambiguous or closed results omit the stored checkpoint and selection rows. Exact checkpoint data remains authoritative for later trusted retrieval and execution. D06, deployed Tutor, corpus, predecessor runtime and historical artifacts remain at their baseline versions.

### R3 requirements traceability

| Requirement | Code or contract | Verification |
| --- | --- | --- |
| Complete mediation and default denial before transport | `routing.py`, `corpus.py`, adjusted shared and pedagogical contracts | Complete registry challenge, unknown categories and same-category future intents, direct helper calls, default and fallback tests |
| Safe save handling and minimal projection | `routing.py`, intent matrix | English and Vietnamese requests, pending end and pause, closed and ambiguous status paths, real MCP canary and projection mutation |
| Full observable boundary and safe failures | `retrieval.py`, `corpus.py`, `challenge.py`, `integration.py` | Zero calls under protection, both live wire representations, schema-valid nested canaries, raw exception and log checks |
| Exercise and feedback scope integrity | `feedback.py`, `routing.py`, `corpus.py` | Partial, scoped, stale, conflicting, copied and echo controls, paired S04 and authored combined keys, Reading R2 tripwire |
| Independent challenge and predecessor preservation | `challenge.py`, opt-in integration, `run.sh` | Historical and mutation controls, deterministic and live suites, fresh P05 smoke, retained replay and scale evidence |

### R3 acceptance gates

| Gate | R3 disposition |
| --- | --- |
| A. Bounded dispatch | Pass. All 33 registered intents have explicit challenge cases. The original 47 bilingual routing fixtures and normal reading, teaching, evidence and state routes passed. |
| B. Exact sessions | Pass. Real exact UUID and revision, opposing owner/skill, multiple candidates, scoped topic and closed continuation. Protected requests made zero session reads. |
| C. Feedback boundaries | Pass for the reference layer. Both original defects fail on historical implementations and pass on R3. The independent challenge covered final values, corpus opens, real MCP calls, both wire representations and failure paths. |
| D. Cursor recovery | Pass. Live stale cursor replacement and deterministic invalid, mismatched and incomplete page checks. |
| E. Save proposals | Pass. Actual actions, zero-call deferral, minimal ready previews and no-write behavior. Both owner revisions and all 18 relation hashes matched around the challenge. |
| F. Existing behavior | Pass. Fresh P06.1 and P05 smoke regressions. Retained verified P03–P05 replay and scale evidence. |

R3 changes the six reference or test modules `routing.py`, `retrieval.py`, `feedback.py`, `corpus.py`, `conformance.py`, and `integration.py`. It adds `challenge.py` and links it through `run.sh`. It updates the feedback and shared routing contracts, the intent matrix, this traceability report and the routing test report.

P06.3 owns trusted current-exercise capture and lifecycle transitions, verified learner provenance, exercise identity and modality, durable observation identity and replay protection. The reference can compare a captured exercise with the adapter's current object and requires verified clear context for ordinary reads. P06.4 and P06.5 own authorization and persistence. The live lab used the existing Python protocol client. Production client visibility, direct tool access, cached pages and traces still need deployment verification.
