# P00 — Acceptance Criteria / Independent Audit Contract

P00: all seven artifacts present, source baseline and observations explicit, data and security boundaries defined, open decisions named; owner review required. No implementation claim. Tests below are planned, not executed. P09 auditor must derive independent tests and report evidence, not assume Codex reports are correct.

| ID | Requirement | Test / expected outcome |
|---|---|---|
| AC-01 | FR-01/08/10 | Create two sessions and tracks; resume exact unfinished item on second device; topic does not advance unrelated unit; no completion without evidence. |
| AC-02 | FR-02/03/04 | Introduce A,B in session 1; C in session 2 same date; revisit A; daily unique=3, session 2 new=C, revisit not counted new; same expression/POS/sense merges sources; different sense stays separate. |
| AC-03 | FR-05/06 | Fixture initial due tomorrow; stages 0→1→2→3→4→5; cap; early success; assisted due and early; failed review resets; not_assessed no lapse; same-day retest no stage/count growth. Verify proposed clarifications after explicit policy freeze. |
| AC-04 | FR-07/12 | Repeated error creates two occurrences and one group; suspected cause not verified; independent successful retest changes status only per defined criteria; no automatic closure from feedback alone. |
| AC-05 | FR-09/12 | Unseen and repeat attempts separate. S04 provisional/disabled grading cannot enter verified accuracy or band; no audio/no pronunciation unsupported. Rubric scope retained. |
| AC-06 | NFR-02 | Send event twice, timeout then receipt lookup, same ID different payload, two concurrent writers with same expected revision. Exactly one mutation, explicit conflict, no partial history. |
| AC-07 | NFR-02/08 | Deliberately invalid second event in atomic batch; no writes. Replay committed ordered ledger and imported baseline; projections match canonical snapshots. |
| AC-08 | NFR-01/09 | Anonymous, wrong user, expired auth, direct writes, DDL/delete denied using actual runtime credential. Confirm administrative plugin excluded from learning data plane. RLS/grants/functions reviewed. |
| AC-09 | FR-15 | Before consent no event saved. After explicit/standing consent observed data only; revocation prevents future autosaves. Hypothetical example never counted. |
| AC-10 | NFR-07/10 | Review across Vietnam midnight and UTC boundary; recorded local dates correct. Offline pending event retained with stable ID; stale replay conflict, no silent reset; recover receipt. |
| AC-11 | FR-11/16, NFR-03/04 | 20k synthetic items/100k reviews/10k errors/2k sessions; query due oldest-first limit 10, pagination, monthly summaries and daily/session words. Measure p95; return bounded records and actual query plans. No full-history prompt. |
| AC-12 | FR-13/14, NFR-06 | Import same checkpoint twice; no duplicate; conflicting or incomplete history quarantined; unknown historical events not fabricated; restore into isolated environment and compare rows, due dates, revisions and checksums. |
| AC-13 | NFR-05/09 | Report actual database bytes, index/ledger overhead and quota. Search repo and outputs for secrets/personal records. No production writes before approval. |
| AC-14 | FR-14/NFR-01 | Authorized export, correction and deletion tested with synthetic data; normal learning API cannot erase history; privacy deletion and backup retention documented. |
| AC-15 | FR-01/16 | Actual ChatGPT and Codex both use restricted learner API, cross-device write/read and receipt verified; capability limitation triggers BLOCKED, not fallback to unrestricted SQL. |

## Verdict
PASS: all P0 requirements and safety gates satisfied with reproducible evidence; approved performance and recovery targets met. PASS_WITH_LIMITATIONS: only explicitly accepted noncritical limitations, with impact and workaround; no security, integrity, consent, SRS correctness or core cross-device gate failures. FAIL: any such critical failure, unverifiable required behavior, or missing necessary evidence. P09 records actual commands, fixture IDs, expected/observed, file/commit and severity; no edits to canonical corpus or production data.

## P00 completion checklist
- [x] Inspected targeted source files and verified pinned hashes.
- [x] Read-only database privilege/migration metadata inspected.
- [x] Logical requirements, data contract, security, implementation sequence and planned tests drafted.
- [ ] Owner review of default consent, SRS edge clarifications, security gateway and backup targets.
- [ ] P01 physical schema/ERD and executable tests (next work package).

## P02.1B distribution acceptance additions

AC-15 remains open until actual cross-client write, receipt and read-back are verified. Retain ChatGPT and Codex in the gate and record equivalent support evidence or explicit limitations for every additional client target.

| ID | Requirement | Test / expected outcome |
|---|---|---|
| AC-16 | NFR-11/12 | Install twice with separate projects, owners, OAuth grants and signing keys. Same event IDs stay independent. Each direction of foreign credentials and client misbinding fails. Verify direct RPC resource, permission and owner enforcement. |
| AC-17 | FR-17/18 | Use eligible clients against one learner. Verify matching authoritative progress, revisions and receipt behavior, including fresh conversations. Record documented-only and unsupported client/account contexts explicitly. |
| AC-18 | NFR-13 | Validate eligible hosted HTTPS OAuth, direct RPC guards and finite Streamable HTTP with learner computer off. Record Free-plan availability, limits, pause behavior and any separate client entitlement. |
| AC-19 | NFR-14 | Install from clean checkout. Rehearse safe upgrade, key rotation, backup and restore. Compare state and receipts before and after. Keep operator rollback and recovery evidence. |

Local passing checks are partial evidence for AC-16 and AC-17. Complete hosted and release-gate testing in P02.1C and P08. P09 validates the evidence independently.

## P03.1 policy acceptance

Use the [P03.1 policy fixtures](p03-1/POLICY_ACCEPTANCE_FIXTURES.md) for AC-01 through AC-10 where mapped, and for the relevant legacy and correction gates in AC-12 and AC-14. They define expected results and do not record runtime passes. AC-15 remains open. [Policy-to-event traceability](p03-1/P03_1_POLICY_FREEZE_REPORT.md#policy-reconciliation-and-implementation-map)
