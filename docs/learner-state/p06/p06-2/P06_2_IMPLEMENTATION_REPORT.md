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

## Acceptance gates

| Gate | Review result |
| --- | --- |
| A. Bounded dispatch | Pass. Deterministic intent fixtures, source selection, and actual scope-limited profile, summaries, vocabulary, errors and receipt reads. |
| B. Exact sessions | Pass after fixture remediation. Independent P05 checkpoint and revision, exact UUID, opposing skill and owner, verified topic binding, candidate ambiguity and closed unfinished work. |
| C. Feedback boundaries | Pass for the isolated controls. Partial and paired answers, independent evidence checks, recall target guard and unavailable grades. Client trace visibility remains unverified. |
| D. Cursor recovery | Pass. Actual stale cursor replacement and deterministic invalid-cursor, mismatched revision and incomplete page cases. |
| E. Save proposals | Pass. Preview-only fields, quoted-action rejection and no-save operation absence. No Tutor mutation across either read-integrity window. |
| F. Existing behavior | Pass. Fresh P06.1 protocol and denial regression. P01–P05 evidence is retained, including the original P03–P05 replay and scale rerun. |

See the [test report](ROUTING_AND_INTEGRATION_TEST_REPORT.md) for commands, exit statuses and limits.

## Follow-on dependencies

P06.3 needs independently verified source identity and scope, actual learner-origin observations, stable observation IDs, evidence modality and a trusted issuer with replayable provenance. P06.4 and P06.5 own the scoped authorization, stable batch/event IDs, submission, receipt verification and recovery work. New lineage for closed continuation and live assessment visibility still require their respective contracts.

Retain `P02_1B_BLOCKED`, `S1_BLOCKED` and `WAIT_FOR_UPSTREAM`. AC-11 and AC-15 remain open. Hosted OAuth, verified retention and accuracy, IELTS band estimates, automated error resolution and production saves remain unavailable. [P06 dependency record](../p06-1/P06_INTEGRATION_DEPENDENCIES.md) · [P00 acceptance criteria](../../ACCEPTANCE_CRITERIA.md)
