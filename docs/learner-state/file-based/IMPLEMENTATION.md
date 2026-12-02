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

The first integrated save replays the full committed ledger on the runner. Content-addressed pages limit published changes, but working-set and compute bounds for large histories remain open. Maintenance uses the decay index to find the next eligible items and avoids replay on no-op runs. It still replays the ledger when publishing a decay batch.
