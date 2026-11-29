# SRS storage and fixtures

Store observation, consent and policy in the ledger. Use vocabulary state for current level, stage, last outcome, latest review day, due day, review/lapse counters, last advancement day and revision. Use review history for activity kind, schedule eligibility, previous and new stage/level/due, and which counters changed. Join the event for assistance, evidence and policy. A pattern can have no schedule. Introductions and re-encounters require no review row.

| Level | Meaning | Evidence |
| --- | --- | --- |
| 0 | Not assessed, or failed | Separate explicit outcomes |
| 1 | Assisted | Help such as a hint, multiple choice or initial letter |
| 2 | Recalled | Correct independent meaning or form |
| 3 | Productive | Correct independent use in new context with appropriate meaning, grammar and collocation |

Stages 0 through 5 map to 1, 2, 3, 7, 16 and 30 calendar days. Compute date addition in learner-local dates. `srs-v1-draft` records the mapping and carries no approved reducer.

| Case | Schedule expectation or owner decision |
| --- | --- |
| New item, no assessment | Stage 0 and due tomorrow for a scheduled item. Proposed explicit initial Level 0 `not_assessed`, count 0, last review unknown and no lapse. |
| First assessment | Stage 0 and due tomorrow under the current initial-rule reading. First-assessment counter and after-due first assessment require approval. |
| Due or overdue independent success | Advance one stage and add the new stage interval to local assessed day. Stage 5 stays at 5 and gets 30 days. |
| Early independent success | Keep stage and date. Record evidence. |
| Failed recall | Reset stage to 0 and due tomorrow. The written rule increments lapse. Confirm first, assisted-then-failed and multiple failed events within one local day. Identical retries never count twice. |
| Assisted recall | Preserve stage. If due, due tomorrow. If early, use the earlier of old due and tomorrow. |
| Same-day reassessment | No additional review count. No stage advance under the P00 proposal. An alternative reading allows the first independent success after an assisted outcome to advance if otherwise due. Later same-day failure resets stage. Confirm successful same-day scheduling and the last-advanced timestamp at saturation. |
| Copy or immediate echo | No recall/productive credit. Leave the evidence semantics to P04 scoring gates. |
| Unknown pre-import state | Preserve unknown count, date or stage. Require explicit reconciliation rules before applying ordinary scheduling. |
| Repeated submission | Return original receipt. Change no SRS state. |
| Vietnam midnight and UTC midnight | Group by frozen learner date and verified offset. Retain both observation and receipt. |
| Late/offline | Return conflict or reconciliation status when receipt is absent and history or revision is stale. Preserve pending event and its observation date. |

Execute deterministic P04 tests with an explicit local date and prior state. Do not infer assessments from elapsed time. [Current SRS rules](../../../rules/pedagogy-and-srs.md) · [P00 data contract](../DATA_CONTRACT.md) · [P04 fixtures](fixtures/srs-cases.json) · [Owner decisions](DECISION_LOG.md)
