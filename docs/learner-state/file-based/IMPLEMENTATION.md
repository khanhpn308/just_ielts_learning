# File-based implementation checkpoints

The owner selected the GitHub issue-triggered Actions runtime. The [F00 report](f00/REPORT.md) records the development exception and actual Project evidence. The frozen rule register remains normative.

## F01

- Tutor instructions live in `agent-runtime/`. Install `PROJECT.md`, then use the pinned core, router and one or more selected contracts. The answer catalog has a separate path. The local route auditor checks Vietnamese command examples and routes without invoking Project.
- The prompt route has no answer or transcript links for the default practice paths. A complete matching submission can open the corresponding answer file. Partial submissions receive scoped qualitative feedback where whole-file retrieval would reveal unsubmitted answers. GitHub connector access is repository-wide, so F07 must verify that Project follows the route.
- The [observation schema](../../../file_learning/schemas/v1/observation.schema.json) and `file_learning/records.py` validate canonical JSON and the main observation families. Reducers assign schedules. Typed publication metadata, validation of stored projections and the install template are integrated with persistence.
- `file_learning/identity.py` preserves normalization and key escaping from the historical lexical policy. New IDs are deterministic by kind and canonical key. Imported ID mappings take precedence.
- Run `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s file_learning -v` and `ruff check file_learning`. F01 local tests cover route examples, compound requests, default paths, answer isolation, Unicode identity and semantic evidence validation. F04 will audit index navigation, and F07 will measure actual Project behavior where visible.

## F02

`file_learning/policies/file-learning-policy-v1.json` derives intervals, levels and thresholds from the frozen register. `srs.py` implements separate reducers and cycle-based decay. `ledger.py` replays committed observations, checks evidence links and applies explicit amendments. The reducers use civil dates captured with the observation and do not use wall-clock time.

The local suite passed 14 tests, including the 23 frozen L, D, G, E and V vectors. Tests also cover a repeated civil date after a timezone change, same-day recovery after failure, a grammar stability streak and a failed error retest without an actual recurrence. The A and S vectors belong to the analytics and persistence phases. Integrated same-policy replay and Project acceptance remain open.

## F03

`analytics.py` projects evidence into local civil-date partitions and computes exact unions across periods. The overview counts current states separately. Rates expose both operands, and absent duration or a zero rate denominator yields null. Past backlog still requires a replay at the requested historical snapshot. Score drill-down retains provenance and modality.

The 17-test local suite passed, including A01 and A02, exact distinct counts across day partitions, leap-day boundaries, and due versus deferred state. Date-partition parity is local evidence. Persistence integration and scale tests remain open.

## F04

`indexes.py` builds the 17 derived index families and state ranges. Pages have immutable content hashes, bounded rows and bytes, validated key ranges and explicit locators. The reader uses an immutable commit and rejects corrupt or foreign cursors. Ranking applies BR-146 with exact rational comparison across all relevant date pages. A page budget failure prevents an exact-ranking claim.

The 21-test local suite passed. Index tests cover bounded splits, exact ID retrieval, compound filters, later-page priority, pinned continuation, corrupted pages and deterministic rebuild output. The current by-priority reader scans all eligible compact pages. Its latency at the proposed design workload remains to be measured.

`python3 -m file_learning.context_audit` measured local file reads for all 11 representative requests. Estimated control context ranged from 2,079 to 2,650 tokens, excluding Project installation instructions and privately scoped reads. The Reading route used an estimated 1,714 learning-content tokens. The default vocabulary topic used 5,372. These estimates divide file character counts by four and round each file up. Project connector counts, bytes and tokens are unavailable. The historical F00 route is not a comparable baseline.

## F05

The candidate GitHub worker accepts owner-attributed issue-open events in an independently owned private repository. It checks installation and payload binding, uses expected-HEAD publication, and reads back the receipt and checkpoint. A separate content branch keeps synchronized data away from the executable default branch. The installation tool renders a GitHub Actions schedule at 00:15 in the configured IANA timezone. Worker logs contain status and counts. Private issue bodies and result comments have separate GitHub retention.

Normal saves and maintenance update touched state and index pages using copy-on-write ranges and bounded review-day lookups. Verification, corrections and curriculum changes use the reference replay path. Tests compare a bounded save plus maintenance against a full replay. The overview carries the date used for due counts.

See [installation and recovery](INSTALLATION.md), [security and privacy](SECURITY.md), and the [hosted worker evidence](PROJECT_E2E.md).

## F06

The migration executable verifies identity mapping, event sequence, receipts and coverage. The synthetic fixture preserves an unknown observation date and incomplete receipt range. It compares the historical stage and schedule separately from an intentional new-policy early advancement.

## F07

The private hosted worker acquired a lock, persisted two original assessments and an error, verified the receipt, returned the original result on retry, served a ranked query and processed explicit sync. [Project acceptance](PROJECT_E2E.md) remains BLOCKED in this workspace because ChatGPT returned HTTP 403.

## F08

See [scale and timing measurements](SCALE.md) and the [context audit](CONTEXT_AUDIT.md). The local workloads do not establish Project connector limits or production save latency.

## Inventory and qualification

| Role | Location |
| --- | --- |
| Human specifications and decisions | This directory, the frozen SRS register, installation, security, context, scale and Project E2E reports |
| Development entry | Root `AGENTS.md`, `TRACEABILITY.md`, Python unit tests and F00 evidence |
| Project Tutor | `agent-runtime/PROJECT.md`, `core.md`, `router.json`, prompt and assessment routes, selected study/session/assessment/sync/request/evidence contracts |
| Machine policy and schemas | `file_learning/policies/`, `file_learning/schemas/v1/` |
| Deterministic engine | `file_learning/` identity, evidence validation, lexical/grammar/error SRS, decay, ledger, analytics, index, storage, GitHub worker, bootstrap, export, migration and sync modules |
| Learning materials | Existing `knowledge/`, `library/`, `curriculum/`, `principles/` and scoped catalog paths |
| Private records | Independent synthetic repository, authoritative `learning-state` ref |

The 32-test candidate suite executed all 29 frozen design vectors. The [BR matrix](TRACEABILITY.md) lists each frozen requirement and the scope of recorded evidence. Test commands are `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s file_learning -v`, `ruff check file_learning` and `git diff --check`.

| Marker | Status | Evidence or limitation |
| --- | --- | --- |
| `PROJECT_CONTEXT_ROUTING_PASS` | FAIL | Historical pre-submission key read. Owner moved corrective acceptance to F07. |
| `PROJECT_RUNTIME_FEASIBILITY_PASS` | PARTIAL | Six F00 gates passed. The owner selected the runtime and accepted the development-stage exception. |
| `FILE_CONTRACT_QUALIFIED` | PARTIAL | Local schema, date, identity and metadata tests. Some record family and live failure coverage remain open. |
| `FILE_SRS_PARITY_PASS` | PARTIAL | Frozen local vectors and synthetic replay. Full requirement and integrated Tutor assessment coverage remain open. |
| `FILE_ANALYTICS_PARITY_PASS` | PARTIAL | Local period and incremental parity plus hosted all-time report. Complete score and historical scenario coverage remain open. |
| `FILE_INDEX_RETRIEVAL_PASS` | PARTIAL | Local exact ranking, corruption and compound retrieval. Hosted fixture due and errors confirmed. Production-scale transport remains unverified. |
| `FILE_ATOMIC_SAVE_PASS` | PASS | Hosted synthetic receipt, atomic commit and exact retry verified. Local incremental and conflict cases passed. |
| `FILE_CHATGPT_WEB_E2E_PASS` | BLOCKED | Browser HTTP 403. Owner's integrated Project run required. |
| `FILE_STORAGE_SCALE_BENCHMARK_COMPLETE` | PARTIAL | Design and stress workloads measured locally. Hosted production-scale latency and complete validation costs unavailable. |
| `FILE_CONTEXT_ROUTING_PASS` | PARTIAL | Structural prompt/key isolation and local tests. Actual integrated Project routing unverified. |
| `FILE_CONTEXT_BUDGET_QUALIFIED` | PARTIAL | Local measured source bytes and estimates only. |
| `FILE_DAILY_MAINTENANCE_PASS` | PARTIAL | Local catch-up, no-op, bounded updates and replay. Actual scheduled invocation remains unverified. |
| `FILE_PRIVATE_INSTALLATION_PASS` | PARTIAL | Hosted independent private install and scoped archive verified. Deployment protection settings and connector permissions remain open. |
| `FILE_REQUEST_ONLY_SYNC_PASS` | PARTIAL | Hosted explicit installation-metadata sync, unchanged personal state, local path protection. Hosted material-changing sync and Project acceptance remain open. |
| `FILE_BASED_LEARNER_STATE_QUALIFIED` | BLOCKED | Mandatory gates above remain open. |

The public upstream's `main` ref remains `185a986e9e32a0f418fba2cec89d9c809d511f5a`. Production learner data was outside this work. The integrated fixture uses synthetic learner evidence only.
