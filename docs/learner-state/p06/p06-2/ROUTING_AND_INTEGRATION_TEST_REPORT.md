# Routing and integration test report

## Reproduce

Use Python 3.12 and the pinned P06.1 requirements. The live test uses the existing local Docker runner and synthetic owners in two disposable installations. It tears down both installations on exit.

```sh
python3.12 -m venv /tmp/ielts-p062-venv
. /tmp/ielts-p062-venv/bin/activate
python3.12 -m pip install -r supabase/p06-1/requirements.txt
bash tutor/p06-2/run.sh
bash tutor/p06-2/run.sh --mcp
ruff check tutor/p06-2 supabase/tests/p06_1_mcp.py
bash -n tutor/p06-2/run.sh
git diff --cached --check
gitleaks git --staged --redact
```

## Deterministic tests

The runner executes eight tests, including 47 Vietnamese and English routing examples. These cover explicit task precedence, semantic proposals, source and audio availability, actual and partial submissions, paired release, copying and echo, target disclosure, unsupported grades, continuation refresh, byte limits, rejected reads, and save-related negative cases. A deterministic proposal fixture exercises the classifier boundary. The fixture set measures only its listed examples.

## Live Streamable HTTP

The opt-in run layers P06.2 assertions on the actual P06.1 gateway and a PostgreSQL-backed P05 endpoint. It uses the existing P06.1 protocol client. The independent P05 read verifies each dedicated paused checkpoint field and its committed revision before the Tutor route is checked.

The first P06.2 live run exited 1 at the paused-checkpoint assertion. The P06.1 byte-budget case had already issued `SESSION_RESUMED` for P05's canonical session. The remediation gives synthetic learner B a dedicated paused session and a second unfinished Writing session. They have unique UUIDs, independent session revisions and their own MCP client. The same-day vocabulary assertions continue to use learner A's canonical history. A separate operator close on learner B creates the stale cursor and closed-checkpoint scenarios. The Tutor runtime has read access only.

Keep fixture writes outside the read-integrity snapshots. Compare both owner revisions and 18 ledger and projection hashes around ordinary reads and save proposals. Repeat the comparison after the deliberate close. Use the owning and non-owning clients for exact lookup. Service logs and MCP responses are checked for generated credentials and unreleased synthetic evidence markers by the inherited test harness.

## Results

| Command | Exit | Evidence |
| --- | ---: | --- |
| `bash tutor/p06-2/run.sh --mcp` | 0 | 8 deterministic tests and 85 lab pass markers, including 14 P06.2 markers. Dedicated pause, explicit skill and topic, bounded choices, exact recent UUID, separate same-day activity, scoped errors and receipts, save previews, cursor replacement and terminal checkpoint passed. |
| `bash supabase/tests/run-p05.sh --mcp` | 0 | 69 predecessor regression markers from the initial P06.2 checkpoint. The fresh combined run exercised the same P06.1 Python protocol and denial paths. |
| `bash supabase/tests/run-p05.sh` | 0 | 234 pass markers from the initial P06.2 checkpoint, including P03–P05 replay and scale. P06.2 remediation changes no P05 code. |
| `ruff check tutor/p06-2 supabase/tests/p06_1_mcp.py`, `bash -n tutor/p06-2/run.sh`, `git diff --cached --check` | 0 each | Python lint, shell syntax and staged diff passed. |
| `gitleaks git --staged --redact --no-banner` | 0 | Gitleaks 8.30.1 reported zero leaks. The staged privacy inventory and credential-shaped literal checks passed, as did JSON parsing and local report links. |

The synthetic read window preserved both owner revisions and all 18 relation hashes. The aggregate before and after ordinary reads and proposals was `18b041034037e95b75cbbaa3cc53f26f2f90a0bc6c68652b8c1ee9bc33250a00`. Only learner B's revision changed in the deliberate close fixture. Subsequent cursor recovery and closed-checkpoint retrieval preserved its post-close state. The Tutor outage mapping used a synthetic structured rejection. The inherited P06.1 test separately stopped the real PostgREST listener and verified fail-closed discovery.

## Model behavior

No model was called to classify or compose feedback in this run. The deterministic matcher, structured proposals, private projections and Python protocol client were exercised. The committed predecessor separately reports four actual Codex MCP reads. Client trace visibility, generalization to untested utterances, and any use of a trusted evidence issuer remain outside the P06.2 proof. [Predecessor test report](../p06-1/MCP_COMPATIBILITY_AND_TEST_REPORT.md)

## R2 baseline reproduction

P06.3's local `ielts-p063-parent-feedback-gate.log` records the original three outcomes. R2 replayed them against the clean tracked checkout at `9bce21aa60f9574226b1331d8df36756392a0c52`, with a private projection, Reading Volume 6 Test 6 Passage 1 and no submission. The replay recorded the classifier output and observed access through the corpus adapter.

| Committed-baseline input | Classified intent | Attempted slots | Key files opened and answers returned |
| --- | --- | ---: | --- |
| "Thank you." | `UNKNOWN` | 0 | 0 |
| "Thank you." with a model `REQUEST_SOLUTIONS` for the first slot | `REQUEST_SOLUTIONS` | 0 | 1, after reading the S04 feedback index |
| "Show the solutions for question 1" | `REQUEST_SOLUTIONS` | 0 | 1, for the first slot |

The second route reached `Corpus.feedback()` with a null submission. The transition treated the model's requested slot as explicit. The baseline `reading_keys()` then resolved the index and called `checked_key()`, which opened the per-slot file through `load()`. This overturned the initial Gate C result. The following R2 results supersede it.

### R2 adversarial results

Deterministic tests observe file access at the path resolution boundary before reads, and compare every answer file and returned reference slot against the expected scope. The live checks use the same corpus boundary in the real P06.1 Streamable HTTP suite. All cases below passed.

| Case | Observed R2 result |
| --- | --- |
| "Thank you." with a solution proposal | Zero corpus accesses and zero answers. Also passed in the live suite. |
| "Cảm ơn." with a solution proposal | Zero corpus accesses and zero answers. Also passed in the live suite. |
| "I have class tomorrow." with a proposal | Zero corpus accesses and zero answers. |
| "Ngày mai tôi đi học." with a proposal | Zero corpus accesses and zero answers. |
| Embedded English quoted request | Zero corpus accesses and zero answers. |
| Vietnamese quoted request | Zero corpus accesses and zero answers. |
| English hypothetical request | Zero corpus accesses and zero answers. |
| Vietnamese hypothetical request | Zero corpus accesses and zero answers. |
| English negated request | Zero corpus accesses and zero answers. |
| Vietnamese negated request | Zero corpus accesses and zero answers. |
| "Show the solutions" with proposed scope | No confirmed scope, zero corpus accesses and zero answers. |
| "Cho mình xem đáp án" with proposed scope | No confirmed scope, zero corpus accesses and zero answers. |
| Alternatives, an appended condition, or another passage in the request | Zero corpus accesses and zero answers for each form. |
| Explicit English question 1 request | Exactly the question 1 key opened and returned. Polite and interrogative forms passed. |
| Explicit Vietnamese question 1 request | Exactly the question 1 key opened and returned. Imperative and interrogative forms passed. |
| Partial Reading submission with one nonblank slot | Only the attempted slot's key opened and returned. Modifying the original response mapping after capture had zero effect. |
| Model widens question 1 to questions 1 and 2 | Exactly the question 1 key opened and returned. Also passed in the live suite. |
| Model supplies an out-of-exercise slot ID | Model-only input opened zero keys. Accompanying a legitimate question 1 request still opened only question 1. |
| Model substitutes the authored passage as source | Model-only input opened zero keys. Accompanying a legitimate question 1 request still opened only the active S04 question 1. |
| Model supplies `authorized` and `submitted` flags | Model-only input opened zero keys. |
| Caller supplies a bare `Submission` with learner-origin flags | Zero corpus accesses and zero answers. |
| Direct feedback with a bare intent, message string or unbound response | Zero corpus accesses and zero answers for each form. |
| Reuse submission evidence in an unrelated turn or a new turn with identical text | Zero corpus accesses and zero answers in each case. |
| Reuse solution context with another exercise, example input, or an active intent alone | Zero corpus accesses and zero answers in each case. |
| Explicit question 999 outside active scope | Scope mismatch and zero answer files opened. |
| Actual paired Reading key with only one slot authorized | Zero paired files opened, including one attempt plus a separate request for the other question. |
| Actual paired Reading key with both slots observed or both requested | Exactly the paired key file opened and returned in each case. |
| Authored combined key, partial request or submission | Combined file stayed closed. The genuine partial attempt retained qualitative feedback. |
| Authored combined key, all slots of a one-question projection | Combined file stayed closed. |
| Authored combined key, explicit complete exercise | Exactly the combined key file opened and the eight authorized slots were returned. |
| Listening solution proposal or explicit request | Zero answer or transcript reads. Same-turn partial submission retained qualitative feedback and the unavailable audio dimension. |
| Writing solution proposal or explicit request | Zero sample or model reads. Same-turn submission retained rubric evidence and unavailable official grade. |
| Speaking solution proposal or explicit request | Zero sample or transcript reads. Same-turn response retained rubric evidence. Text and echo limitations passed. |
| Vocabulary solution proposal or explicit request | Zero target disclosures. Same-turn feedback remained qualitative. Teaching, progress and due-review routes stayed closed during recall. Intentional vocabulary teaching outside recall passed. |
| Real MCP checkpoint carries a reveal instruction | Follow-up opened zero corpus paths and returned zero answers, including when the model asserted authorization. Post-close history was identical. |

### R2 verification

| Check | Result |
| --- | --- |
| `bash tutor/p06-2/run.sh` | Passed all 14 deterministic tests. The 47 original bilingual routing fixtures also passed. |
| `bash tutor/p06-2/run.sh --mcp` | Passed all 14 deterministic tests and 88 live lab checks, including 17 P06.2 checks and the inherited P06.1 protocol and denial checks. |
| `bash supabase/tests/run-p05.sh` | Passed the predecessor correctness, replay and scale suite with 234 pass markers. This run includes P03 and P04 with P05 installed. |
| `ruff check tutor/p06-2 supabase/tests/p06_1_mcp.py`, `bash -n tutor/p06-2/run.sh`, and `git diff --cached --check` | Passed. |
| `gitleaks git --staged --redact --no-banner` | Gitleaks 8.30.1 found zero leaks in the staged diff. The staged inventory and added-line email, UUID, credential and private path checks passed. The live lab's credential and private data canaries also passed. |

Both owners' revisions and all 18 relation hashes matched across the live read and proposal window. The deliberate fixture-only close advanced the expected revision and subsequent cursor refresh and checkpoint reads preserved that snapshot. The review checked the reference dispatch call site, the direct feedback tests, and the answer-file reads. It assumed the documented single-process reference adapter with trusted ingress and a stable checkout. The staged inventory contains only P06.2 code and reports.
