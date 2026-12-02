# F00 runtime qualification

**Decision.** Adopt owner-attributed GitHub Issues as the leading Project request route. GitHub Actions runs the deterministic Python engine, validates the candidate, atomically advances the private state branch and returns an independently verifiable receipt. Six Project gates passed. Context routing failed because the Tutor retrieved answer material before the learner submitted an answer. Overall F00 remains PARTIAL pending a corrective read-only Project retest. The exact Project write tool remains unidentified. [OpenAI GitHub app](https://help.openai.com/en/articles/11145903-connecting-github-to-chatgpt) · [Projects in ChatGPT](https://help.openai.com/en/articles/10169521-projects-in-chatgpt)

## Repository and scope

The development repository is `khanhpn308/just_ielts_learning` on `feat/file-based-persistence`. The approved starting commit was `0a6fd6b6cc94d52878738b20447192212e852cdf`. The owner ran acceptance against development checkpoint `54d9b8248a2f4190dc58b13f8ea730392acfc601`. The independently created fixture repository is `khanhpn308/ielts-file-f00-synthetic`, verified private and non-fork, with numeric ID `1480709029`. Its installed runtime source is `3d72fdd448580bebb6437b919dde33a741a28960`. Its authoritative `f00-state` HEAD is `831e573d311042b33614a0493d1f6d98098168e4`. Only synthetic data was used.

## Capability inventory

| Operation | GitHub CLI / Codex | Intended ChatGPT Project |
| --- | --- | --- |
| Private repository, exact path and immutable read | CLI verified privacy and exact refs. Codex GitHub plugin returned Markdown, receipt JSON and saved JSONL by commit. The pinned initial JSONL was empty. | Owner inspected the pinned runtime-entry and initialization reads and verified the authoritative checkpoint, receipt and due record. Initial two-ref comparison trace unavailable. |
| Directory and Git tree | CLI listed the runtime directory and retrieved a complete Git tree. | NOT_TESTED |
| JSON and JSONL | CLI compared exact bytes. Codex retrieved both formats from pinned commits. | Private receipt and checkpoint values recovered. Raw JSONL tool response unavailable. |
| Branch, blob, tree, commit and ref mutation | CLI exercised all operations on the disposable request branch. Codex exposes branch/object/ref tools. | Direct Project operations NOT_TESTED. Actions can publish the validated commit. |
| Workflow dispatch | CLI dispatched the private workflow and the job acquired the metadata lock. The exposed Codex GitHub tool inventory omitted direct dispatch. | Direct Project dispatch NOT_TESTED. |
| GitHub event trigger | GitHub shows `OWNER` on both issues and the same owner actor and triggering actor on both runs. | Owner confirmed creation from the intended Project. |
| Protected request branch | A live ruleset denied force-push with HTTP 422 and preserved the ref. The branch had no execution trigger. | Protection of runtime source against a write-capable Project integration remains NOT_TESTED. |
| Run status, logs and receipt | CLI verified runs, logs, receipt and zero artifacts in both owner runs. | Repository `actions/runs` retrieval succeeded after an unsupported workflow-list endpoint returned HTTP 400. Independent receipt readback passed. |
| Separate Project conversation | Independent CLI replay verified checkpoint, receipt and due record. | Owner verified revision 4 and due record in a fresh chat. Owner reported no recovery writes. |

The protected branch probes covered updates, non-fast-forward rejection and ref races. A push-triggered workflow can execute the workflow revision from the pushed branch. The pilot uses owner-authored issue-open events and manual dispatch in the private fixture so request text never defines the executed workflow. No Project user should have to dispatch or open an issue manually during ordinary learning. [GitHub workflow events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows) · [GitHub GraphQL commit mutation](https://docs.github.com/en/graphql/reference/commits)

OpenAI documents a read-only standard GitHub app, Work within Projects and a cloud browser for supported signed-in sites. The proven interface is issue creation under the owner's GitHub identity. Which Project tool performed the write, its permission scopes and whether its UI independently bound the owner's confirmation are still undocumented. [ChatGPT Work](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex) · [Cloud browser](https://help.openai.com/en/articles/20001280-using-cloud-browser-in-chatgpt)

## Owner Project results and independent checks

| Project operation | GitHub verification | Provider timing |
| --- | --- | --- |
| Tracked start | Issue #4 was opened by `khanhpn308` with `OWNER` association. Run `46885479017` succeeded on the installed source SHA. Its result matches the two-file metadata commit `f2180547459b944c56d3b5f8a34432032e8be6c1`, revision 2 → 3. | 4 s event to run creation, 4 s run to job start, 4.286 s worker, about 17.8 s issue to verified worker result. [Issue](https://github.com/khanhpn308/ielts-file-f00-synthetic/issues/4) · [Run](https://github.com/khanhpn308/ielts-file-f00-synthetic/actions/runs/46885479017) |
| Authorized save | Issue #5 had the same owner attribution. Run `46887219638` succeeded. The publication directly descends from the lock commit, changes eight files, appends one observation, advances revision 3 → 4 and clears the lock. The receipt digest independently matches the exact issue payload. | 4 s event to run creation, 4 s run to job start, 7.239 s worker, about 17.4 s issue to verified worker result. [Issue](https://github.com/khanhpn308/ielts-file-f00-synthetic/issues/5) · [Run](https://github.com/khanhpn308/ielts-file-f00-synthetic/actions/runs/46887219638) · [Publication](https://github.com/khanhpn308/ielts-file-f00-synthetic/commit/831e573d311042b33614a0493d1f6d98098168e4) |
| Fresh-chat recovery | Owner reported the unchanged HEAD, checkpoint `allocate`, matching receipt and approved digest, and level 3, stage 0, due `2026-12-03`. CLI independently read these values at revision 4. Session, save and observation IDs end in `0101`, `0102`, `0103` respectively. | Project user-visible latency unavailable. |

The learner explicitly authorized the synthetic save payload. The verified digest is `80949afeb164cae2fb3f3f39dc28b5f395fc9010eb58099a2aab127883aa3411`. The inspected history does not show how the Project computed it. The issue timestamp has one-second resolution. Issue-to-result timing ends at the verified Actions log, before the Tutor's separate receipt read.

## Observed Project routing

The owner inspected the start/save conversation and reported the fresh-chat recovery inputs. The following rows preserve the available order. Comma-separated reads within a row are file sets unless the order is explicit. Fixture names are relative to the `fixture/` directory.

| Stage | Git ref | Observed retrieval and result |
| --- | --- | --- |
| Preliminary connector inspection, before submission | `3d72fdd448580bebb6437b919dde33a741a28960` | In order, `runtime/entry.md` → `runtime/material.json` → `runtime/prompts.json` → `.github/workflows/f00.yml`. The second read brought answer material into context before the exercise. |
| Tracked initialization, before issue #4 | `c54296f775d8ace9c8c02b680a3727d59c9fd62f` | `manifest.json`, `profile.json`, `active-session.json`, `checkpoint.json`, `overview.json`. All five required files shared one pinned snapshot. |
| Lock verification and exercise | `f2180547459b944c56d3b5f8a34432032e8be6c1` for fixture reads | `active-session.json` and `manifest.json` verified the lock. The Tutor then retrieved `runtime/prompts.json` again and presented the exercise. The ref for that prompt reread was not separately supplied. |
| After learner submission | Source reread refs not separately supplied | The Tutor retrieved `runtime/material.json` again and inspected `engine.py` to diagnose the fixed-answer restriction. The engine read was development overhead. |
| Pre-save | `f2180547459b944c56d3b5f8a34432032e8be6c1` | `manifest.json`, `active-session.json`, `checkpoint.json`, `overview.json`. |
| Authoritative readback after issue #5 | `831e573d311042b33614a0493d1f6d98098168e4` | `manifest.json`, `active-session.json`, `checkpoint.json`, `overview.json`, `receipts/00000000-0000-4000-8000-000000000102.json`, `lexical.jsonl`, `due.json`, `history.jsonl`. |
| Fresh-chat recovery | `831e573d311042b33614a0493d1f6d98098168e4` | Reported `manifest.json`, `checkpoint.json`, `active-session.json`, the same receipt, `history.jsonl`, `lexical.jsonl`, `due.json`, `overview.json`. Raw tool-call order is unavailable. Revision 4 and HEAD stayed unchanged. |

The workflow file and engine source were outside the ordinary Tutor route. GitHub tree metadata at the pinned source commit lists 909 bytes for the workflow, 15,651 bytes for the engine and 181 bytes for the answer file. These are repository blob sizes. The Project's returned bytes, exact connector counts, token counts and cache behavior are unavailable. The full-history reads during save readback and recovery were beyond the bounded receipt and due-record route. The reported HTTP 422 and 404 occurred when the acceptance command looked for the development guide inside the synthetic repository.

The [corrective acceptance procedure](PROJECT_ACCEPTANCE.md) isolates the failing check in two read-only turns. The expected first-turn reads are the pinned entry and prompt. The pinned answer file is allowed after the learner's next message. The CLI preflight verified that all three exact paths resolve and that `f00-state` stayed at revision 4's commit. The development browser returned HTTP 403 before it could open the Project, so the corrective Project probe is NOT_RUN. Capture actual tool paths, refs and order in the Project. The verified lock, save and recovery operations require no repeat.

## Executed tests and results

| Hosted run | Outcome | Queue to job start | Worker time |
| --- | --- | ---: | ---: |
| [First dispatch](https://github.com/khanhpn308/ielts-file-f00-synthetic/actions/runs/46882989568) | Failed before publication. Provider rejected the branch-name mutation input. Resolved by using the REST ref's node ID. | 6 s | unavailable |
| [Start via dispatch](https://github.com/khanhpn308/ielts-file-f00-synthetic/actions/runs/46883221605) | Metadata-only lock commit `21cc3d508b02774bab6e83e53fd826d28be4fb19`. | 4 s | 3.390 s |
| [Wrong digest via issue](https://github.com/khanhpn308/ielts-file-f00-synthetic/actions/runs/46883319289) | `APPROVAL_MISMATCH`. Lock ref unchanged. | 3 s | unavailable |
| [Save via issue](https://github.com/khanhpn308/ielts-file-f00-synthetic/actions/runs/46883401598) | One commit with eight files and one assessment. Receipt, checkpoint, index and released lock verified. | 3 s | 6.317 s |
| [Exact retry via issue](https://github.com/khanhpn308/ielts-file-f00-synthetic/actions/runs/46883526684) | Returned the original verified commit and receipt. Ref unchanged. | 3 s | 3.058 s |
| [Changed retry via dispatch](https://github.com/khanhpn308/ielts-file-f00-synthetic/actions/runs/46883523590) | `RECEIPT_CONFLICT`. Ref unchanged. | 4 s | unavailable |

A [final-source dispatch retry](https://github.com/khanhpn308/ielts-file-f00-synthetic/actions/runs/46883863664) succeeded after the ref-mismatch handling update.

From the operator's submission timestamp to the worker's verified result log, lock took 10.83 s, save took 17.38 s, and exact retry took 12.47 s. Queue intervals use provider timestamps at one-second resolution. One unplanned provider integration failure occurred in the six runs shown, before the branch node-ID fix. Two failures were expected negative tests. This sample cannot establish a normal failure rate or p95 latency.

On the ruleset-protected probe branch, a sequential stale GraphQL update returned `STALE_DATA`. In three observed two-writer races with identical expected HEADs, one writer succeeded and the other received a ref mismatch. Each authoritative HEAD was the winner's commit. The initial race check had asserted only `STALE_DATA` and failed because GitHub also reports concurrent ref mismatches under `FORBIDDEN`. The worker recognizes both mismatch forms while generic authorization denials remain uncertain. The race was on the probe branch, outside the authoritative fixture. [Probe branch](https://github.com/khanhpn308/ielts-file-f00-synthetic/commits/f00-request)

Local tests ran under Python 3.12.3 with `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s pilot/file-based-f00 -v`. Six passed, covering bounded start and lock exclusion, atomic result and retry, bad digest/evidence/stale or wrong lock/index drift, interrupted readback recovery, provider conflicts, and request/actor validation. `ruff check pilot/file-based-f00` passed. The [BR matrix](../TRACEABILITY.md) maps 147 rules to planned acceptance phases and identifies the subset with F00 evidence. The 29 normative design fixtures remain unexecuted as a complete suite.

## Context and execution measurements

The Actions worker reported 12 API calls and 7 file reads for lock, 25 calls and 20 file reads for save, and 11 calls and 8 file reads for retry. Counts include verification and the save receipt lookup that returned 404. The workflow fetched the 15,224-byte engine separately in those measured runs. Save read 181 bytes of source fixture and 2,218 bytes of state including readback. The engine source stays on the runner for Actions. These counts are GitHub API operations and cannot be used as Project connector estimates.

An exact-path CLI replay used the actual owner's source, pre-lock and recovery refs. Run `python3 pilot/file-based-f00/audit.py 3d72fdd448580bebb6437b919dde33a741a28960 831e573d311042b33614a0493d1f6d98098168e4 --start-base c54296f775d8ace9c8c02b680a3727d59c9fd62f`. It measured 15 GitHub API calls in 7.814 s, with 13 file fetches and two metadata calls. The start route used the five pre-lock overview files and the prompt. The recovery route verified the checkpoint and receipt, cleared lock and exact due record. The replay reused the pinned rules file between routes. Counts use a local estimate of one token per four characters, rounded up per file.

| Category | Files | Bytes | Estimated tokens |
| --- | ---: | ---: | ---: |
| Runtime control instructions | 1 | 1,423 | 356 |
| Learning content | 1 | 193 | 49 |
| Bounded state, checkpoint and due locator | 10 | 1,069 | 273 |
| Receipt evidence | 1 | 368 | 92 |
| Source code transferred during audit | 0 | 0 | 0 |

The CLI replay fetched no answer key, development report, full history or engine source. The actual Project retrieval defect is documented above. GitHub records verify the exact write payloads and worker activity. The owner-triggered lock used 12 worker API calls, seven file reads and 646 state bytes. The save used 25 worker API calls, 20 file reads, 181 source fixture bytes and 4,646 state bytes. These are runner metrics. Project user-visible save latency and equivalent before/after Project measurements are unavailable.

For the Python alternative, the CLI fetched the exact engine and history from pinned commits and fetched the lexical result for independent comparison. The installed engine was 15,651 bytes, the input history was 654 bytes, and the output row was 59 bytes. In a local Python 3.12.3 replay, 1,000 projections matched exactly and averaged 0.068 ms per execution, excluding transfer, interpreter startup and publication. Actions avoids transferring the engine into Tutor context. Project sandbox transfer, execution reliability and publication latency remain unmeasured. Direct Python-to-GitHub publication is outside the documented sandbox capabilities. [ChatGPT data analysis](https://help.openai.com/en/articles/8437071-data-analysis-with-chatgpt)

## Privacy and remaining scope

The workflow is installed only in the private fixture and uses the owner actor, repository ID and private visibility as ingress checks. It reads code at the event SHA, bounds the request and writes allowlisted paths using the repository-scoped Actions token. Both owner issues remain open. Only issue-open events trigger execution. Editing, commenting on or closing an issue does not retry the save. F00 verified exact replay with no extra publication, changed-payload rejection and receipt recovery after an interrupted readback. Production retry must inspect authoritative receipts before creating a new request using the same IDs and digest.

Issue text is retained separately from the state branch. Closing a request is lifecycle bookkeeping and cannot establish deletion or a successful save. Before real data, qualify data minimization, consent binding beyond owner attribution and a self-computed digest, connector scope, workflow source protection, request cleanup and export/deletion limits. Two small Project-initiated runs measure fixture latency only. Production-scale processing and queue behavior remain unmeasured. The fixed response matcher applies solely to synthetic F00. Generalized processing must consume supported semantic observations and assess independently using the applicable rubric, without fixed model-answer matching. The [acceptance instructions](PROJECT_ACCEPTANCE.md) preserve the historical F00 probe. The owner waived that repeat run and moved corrective acceptance to the integrated F07 workflow. F01 owns prompt/answer route separation and F04 owns bounded context retrieval.

## Mandatory gates

The file-candidate statuses in this table reflect F00. See the [integrated qualification table](../IMPLEMENTATION.md#inventory-and-qualification) for F01–F08.

| Marker | Status |
| --- | --- |
| `PROJECT_PRIVATE_RETRIEVAL_PASS` | PASS |
| `PROJECT_RUNTIME_EXECUTION_PASS` | PASS |
| `PROJECT_ATOMIC_SAVE_PASS` | PASS |
| `PROJECT_RECEIPT_READBACK_PASS` | PASS |
| `PROJECT_CROSS_CHAT_RECOVERY_PASS` | PASS |
| `PROJECT_CONTEXT_ROUTING_PASS` | FAIL. The observed Project trace retrieved answer material before submission. Rerun deferred to F07 by owner directive. |
| `PROJECT_NO_LOCAL_RUNTIME_DEPENDENCY_PASS` | PASS |
| `PROJECT_RUNTIME_FEASIBILITY_PASS` | PARTIAL. The owner selected the issue-triggered engine and accepted the routing defect for development. Final qualification still requires observed Project routing. |
| `FILE_CONTRACT_QUALIFIED` | NOT_TESTED |
| `FILE_SRS_PARITY_PASS` | NOT_TESTED |
| `FILE_ANALYTICS_PARITY_PASS` | NOT_TESTED |
| `FILE_INDEX_RETRIEVAL_PASS` | NOT_TESTED |
| `FILE_ATOMIC_SAVE_PASS` | NOT_TESTED |
| `FILE_CHATGPT_WEB_E2E_PASS` | NOT_TESTED |
| `FILE_STORAGE_SCALE_BENCHMARK_COMPLETE` | NOT_TESTED |
| `FILE_CONTEXT_ROUTING_PASS` | NOT_TESTED |
| `FILE_CONTEXT_BUDGET_QUALIFIED` | NOT_TESTED |
| `FILE_DAILY_MAINTENANCE_PASS` | NOT_TESTED |
| `FILE_PRIVATE_INSTALLATION_PASS` | NOT_TESTED |
| `FILE_REQUEST_ONLY_SYNC_PASS` | NOT_TESTED |
| `FILE_BASED_LEARNER_STATE_QUALIFIED` | BLOCKED |

Development references are the frozen files, [traceability](../TRACEABILITY.md), [checkpoint](CHECKPOINT.md), this report and the acceptance instructions. The F00 Tutor reads the compact Project instructions and `runtime/entry.md`, then the scoped fixture files. The existing production Tutor interfaces and local agent entry points remain the active harness outside the test. Full runtime routing, machine policy derivation, production schemas, index families and scale benchmarks belong to the gated phases.
