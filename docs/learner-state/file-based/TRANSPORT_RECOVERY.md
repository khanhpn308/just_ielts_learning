# Request transport recovery — synthetic qualification

2026-12-02. Development candidate only; production runtime and learner records untouched.

## Implemented

- R01: `SYNC_UPSTREAM` selects the concise direct-preview rule. An explicit learner update request permits a pinned read of the protected source metadata and upstream main ref. Equal commits return UP_TO_DATE without opening an Issue; differences require the existing bounded worker preview, not an assumed complete comparison. No background upstream checks.
- R02: owner-attributed `issue_comment: created` retry of the original Issue, with a digest-only command. Revalidate the original payload and installation; do not edit the Issue. Serialize same-Issue requests. Refuse foreign senders, changed digest, and terminal result replay.
- R03: isolated read-only request-branch trigger probe. It validates the branch's pinned runtime, original owner Issue and payload digest. It does not process a request or publish learner state. This is not an enabled fallback for learning writes.
- R04: PENDING_TRIGGER, RUNNING, FAILED, VERIFIED, UNKNOWN transport states. The worker posts a request-bound running marker and a terminal result with issue number, run ID, request digest and elapsed worker seconds. VERIFIED for a save still requires authoritative receipt verification.
- R05: per-Issue concurrency and trusted GitHub Actions bot terminal result lookup; conflicting bindings fail closed. Existing save receipt idempotency, exclusive session identity and atomic CAS publication remain authoritative. If a terminal comment is lost, the worker may run again; exactly-once execution itself is not guaranteed. Legacy terminal comments block replay. The new hosted retry route still needs acceptance.
- R06: deterministic nearest-rank latency reporting in file_learning/transport.py, with sample count and null for missing samples. Do not equate these timestamps with full user-visible latency.

## Hosted evidence

Development code commit: 2bec36d11ea4e72ad5cc0f8d40530983d573443c
Development validation run: 46927809641 (38 tests passed).

Synthetic runtime commit: f9b6eb0d00580aa99779d7579dc7ac73bef3ff9a
Synthetic validation run: 46927862287 (38 tests passed).

Read-only branch probe: run 46927891211, successful, emitted REQUEST_BRANCH_READ_ONLY_PROBE_PASS.
Probe validated existing Issue #12 only; no new sync request or learning event.
Direct read of pinned learning-content source metadata and upstream main showed equal SHA 185a986e9e32a0f418fba2cec89d9c809d511f5a.
Issue #12 already returned UP_TO_DATE from worker run 46926772839.

Verified unchanged synthetic refs:
- learning-state: 5df304f474bfd787c1e5bd5a3f1e17d665fc40ab (revision 4)
- learning-content: dd063a444871fd3c67b253fbd9f543a77672e76e

## Observed latency baseline before patch

Source: actual Issue creation, uniquely matching worker run creation in the interval, and terminal bot comment timestamps (UTC). Mixed operation types; four observations only. This measures event-to-run creation and run-created-to-result, not isolated Python computation or user-visible latency.

| Issue | Worker run | Operation outcome | Trigger seconds | Run-to-result seconds | Total seconds |
| --- | --- | --- | ---: | ---: | ---: |
| 9 | 46916867827 | LOCKED | 5 | 21 | 26 |
| 10 | 46919460064 | NOT_SAVED | 6 | 14 | 20 |
| 11 | 46922152228 | SAVED | 105 | 22 | 127 |
| 12 | 46926772839 | UP_TO_DATE | 619 | 17 | 636 |

Nearest-rank p50/p95, n=4: trigger 6/619 s; run-to-result 17/22 s; total 26/636 s. Not a statistically robust production benchmark.

## Remaining qualification

- R01: fresh Project command must demonstrate the direct read route and zero new Issue creation when unchanged. Different-commit material preview/sync still requires end-to-end qualification.
- R02/R05: actual hosted owner retry and overlapping trigger acceptance not yet executed. Local regression tests passed; no replay of an existing verified save or preview was submitted.
- R03: read-only branch trigger PASS. No write-capable branch fallback is enabled; security and concurrent write acceptance would be required before activation.
- R04: runtime rules and status functions implemented; actual Project handling of markers needs verification. Unknown is not a failed save.
- R06: baseline measured; post-change Project performance and production-scale distribution remain unmeasured.
- F07/F08 and final qualification remain open. No production cutover or migration authorized.
