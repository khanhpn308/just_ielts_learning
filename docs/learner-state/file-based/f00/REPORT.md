# F00 runtime qualification

**Decision: BLOCKED on ChatGPT Project.** GitHub Actions is the leading execution candidate. The hosted synthetic runs established deterministic processing, one-commit publication and receipt readback when a GitHub owner submits a request through the CLI. The actual Project browser returned HTTP 403 before an authenticated Project opened. The standard ChatGPT GitHub app is documented as read-only. No account-specific writable Project integration has been verified. The Python environment cannot directly make external API calls, and an exact connector-to-sandbox file transfer has not been demonstrated. Defer the F01–F08 implementation sequence and architecture selection pending Project evidence. [OpenAI GitHub app](https://help.openai.com/en/articles/11145903-connecting-github-to-chatgpt) · [Projects in ChatGPT](https://help.openai.com/en/articles/10169521-projects-in-chatgpt) · [Data analysis in ChatGPT](https://help.openai.com/en/articles/8437071-data-analysis-with-chatgpt)

## Repository and scope

The main implementation workspace is `khanhpn308/just_ielts_learning` on `feat/file-based-persistence`. The approved and fetched starting commit was `0a6fd6b6cc94d52878738b20447192212e852cdf`, with no divergence. The implementation checkpoint is `50df906`. The private, independently created fixture repository is `khanhpn308/ielts-file-f00-synthetic` (numeric ID `1480709029`). Its installed runtime source is `3d72fdd448580bebb6437b919dde33a741a28960`. The verified fixture state remains `c54296f775d8ace9c8c02b680a3727d59c9fd62f`. The second lexical slot is reserved for the Project test. No production learner data was read or migrated.

## Capability inventory

| Operation | GitHub CLI / Codex | Intended ChatGPT Project |
| --- | --- | --- |
| Private repository, exact path and immutable read | CLI verified privacy and exact refs. Codex GitHub plugin returned Markdown, receipt JSON and saved JSONL by commit. The pinned initial JSONL was empty. | Account test blocked by HTTP 403. OpenAI documents private access conditional on connection and permission. |
| Directory and Git tree | CLI listed the runtime directory and retrieved a complete Git tree. | NOT_TESTED |
| JSON and JSONL | CLI compared exact bytes. Codex retrieved both formats from pinned commits. | NOT_TESTED |
| Branch, blob, tree, commit and ref mutation | CLI exercised all operations on the disposable request branch. Codex exposes branch/object/ref tools. | Standard app is documented read-only. Separate write-capable integration NOT_TESTED. |
| Workflow dispatch | CLI dispatched the private workflow and the job acquired the metadata lock. The exposed Codex GitHub tool inventory omitted direct dispatch. | BLOCKED without a qualified write tool. |
| GitHub event trigger | Owner opened a private issue. GitHub ran the default-branch workflow. | Issue creation and actor attribution NOT_TESTED. |
| Protected request branch | A live ruleset denied force-push with HTTP 422 and preserved the ref. The branch had no execution trigger. | Protection of runtime source against a write-capable Project integration remains NOT_TESTED. |
| Run status, logs and receipt | CLI read job timings, conclusion and logs. Independent CLI and Codex read pinned receipt. The run had zero artifacts. | NOT_TESTED |
| Separate Project conversation | Independent CLI replay verified checkpoint, receipt and due record. | BLOCKED. No authenticated Project was opened. |

The protected branch probes covered updates, non-fast-forward rejection and ref races. A push-triggered workflow can execute the workflow revision from the pushed branch. The pilot uses owner-authored issue-open events and manual dispatch in the private fixture so request text never defines the executed workflow. No Project user should have to dispatch or open an issue manually during ordinary learning. [GitHub workflow events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows) · [GitHub GraphQL commit mutation](https://docs.github.com/en/graphql/reference/commits)

OpenAI also documents ChatGPT Work within Projects on the web and a cloud browser capable of acting on supported signed-in sites. A writable Work plugin or an owner-attributed issue opened through Work's cloud browser could feed the same Actions pilot. This path is NOT_TESTED in the intended Project. It needs exact approval binding, access scoping, independent receipt readback and acceptable interaction cost before it can qualify. [ChatGPT Work](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex) · [Cloud browser](https://help.openai.com/en/articles/20001280-using-cloud-browser-in-chatgpt)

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

A separate exact-path audit ran with `python3 pilot/file-based-f00/audit.py b829cdc022739c6e7698fcff48e19a1f18aa4a60 c54296f775d8ace9c8c02b680a3727d59c9fd62f`. It measured 12 GitHub API calls in 6.310 s, comprising two metadata calls and ten file fetches. It verified the checkpoint and receipt and located the due record. It reused one immutable rules file without downloading it again. Counts below use a local estimate of one token per four characters, rounded up per file.

| Category | Files | Bytes | Estimated tokens |
| --- | ---: | ---: | ---: |
| Runtime control instructions | 1 | 1,423 | 356 |
| Learning content | 1 | 193 | 49 |
| Bounded state, checkpoint and due locator | 7 | 597 | 152 |
| Receipt evidence | 1 | 368 | 92 |
| Source code transferred during audit | 0 | 0 | 0 |

The audit covered the two-intent synthetic fixture. No answer key, development report or full history was retrieved during replay. Project context, actual connector calls, transfer failure frequency, and production scale are unmeasured. The legacy runtime and F00 exercise have different scope. There is no comparable before/after Project measurement.

For the Python alternative, the CLI fetched the exact engine and history from pinned commits and fetched the lexical result for independent comparison. The installed engine was 15,651 bytes, the input history was 654 bytes, and the output row was 59 bytes. In a local Python 3.12.3 replay, 1,000 projections matched exactly and averaged 0.068 ms per execution, excluding transfer, interpreter startup and publication. Actions avoids transferring the engine into Tutor context. Project sandbox transfer, execution reliability and publication latency remain unmeasured. Direct Python-to-GitHub publication is outside the documented sandbox capabilities. [ChatGPT data analysis](https://help.openai.com/en/articles/8437071-data-analysis-with-chatgpt)

## Privacy and remaining scope

The workflow is installed only in the private fixture. It accepts authenticated owner-originated dispatches and issue openings from a single repository ID. It reads code at the event SHA, uses a bounded parser for request data and writes only known fixture paths. The fixture uses a repository-scoped Actions token and no third-party action or newly hosted service. Issue bodies and workflow dispatch inputs can remain in GitHub, so this transport has only been used with synthetic records. A future Project integration must prove account-specific permission scoping and a trusted consent-to-request binding before real data is considered. The fixed first-assessment reducer is a two-item feasibility fixture. It implements neither the broader SRS engines nor production installation, daily maintenance, export/deletion or upstream synchronization.

The [acceptance instructions](PROJECT_ACCEPTANCE.md) contain the exact owner-side prompts. The private retrieval and tool inventory probe is the only required next action while write availability remains unknown.

## Mandatory gates

| Marker | Status |
| --- | --- |
| `PROJECT_PRIVATE_RETRIEVAL_PASS` | BLOCKED |
| `PROJECT_RUNTIME_EXECUTION_PASS` | BLOCKED |
| `PROJECT_ATOMIC_SAVE_PASS` | BLOCKED |
| `PROJECT_RECEIPT_READBACK_PASS` | BLOCKED |
| `PROJECT_CROSS_CHAT_RECOVERY_PASS` | BLOCKED |
| `PROJECT_CONTEXT_ROUTING_PASS` | BLOCKED |
| `PROJECT_NO_LOCAL_RUNTIME_DEPENDENCY_PASS` | BLOCKED |
| `PROJECT_RUNTIME_FEASIBILITY_PASS` | BLOCKED |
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
