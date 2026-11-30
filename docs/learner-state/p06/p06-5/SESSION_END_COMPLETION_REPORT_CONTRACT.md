# Session-end completion report

| Status | Authoritative meaning |
| --- | --- |
| `CLOSED_VERIFIED` | The exact selected session is closed at the final receipt revision. Its stored fields and close time agree with the authorized closure, all receipts verify and no unresolved observation or open activity remains. |
| `ENDED_WITHOUT_SAVE` | The native stop action is recorded. The report includes the stored checkpoint and disposition of previously registered submissions; it does not establish that unresolved work was discarded or that the session closed. |
| `PENDING` | The next chunk, required evidence or read-back remains outstanding. Manual and standing saves can report `fully_saved: true` with `OBSERVATIONS_VERIFIED` while the session remains open. |
| `PARTIALLY_SAVED` | At least one required chunk verifies and further chunks remain. The reason gives the next condition. |
| `CONFLICT` | The owner revision, checkpoint or identity changed, or the learner reconciled and retired the suffix. Any verified prefix remains visible. |
| `NOT_SAVED` | A definite rejection or failure prevented the first chunk from committing. |

The report uses the exact session UUID and mode, owner revision, stored lifecycle record, unfinished item and next action. The verified receipt list gives chunk order and event IDs. The outcomes list distinguishes introductions, re-encounters and assessments. Failed assessments and computed SRS transitions come from review history, including previous and resulting levels, stages and due dates and whether the review or lapse counter advanced. Practice and error entries refer to canonical attempt and occurrence IDs. Curriculum entries come from canonical track, unit and topic events. Pending work includes stable observation IDs, original times, required event IDs and reasons. Prior observations and excluded work appear separately.

The receipt and outcome lists are bounded by the 130-event manifest. The report returns at most 20 prior session observations and 20 rows for each supplemental practice, error and curriculum list. The pending inventory reads at most 129 entries, enough to signal an observation window that cannot be resolved in the lab. Recent plan discovery reads at most 21 records and flags an incomplete listing. Missing or unverified state produces a bounded reason. The report stores no new transcript and uses the ledger and canonical projections to render completion.

[Approved report fields](../../p03-1/SESSION_END_SAVE_CONTRACT.md#data-and-completion-report) · [P05 receipt and session contract](../../p05/RETRIEVAL_API_CONTRACT.md)

## R3 reporting

`pending_activities` exposes operational metadata for open activity, independently of observations. Qualified deferred activities are included in excluded work with a disposition identifier where available; the provenance of migrated historical dispositions is under review. `fully_saved` is a chunk-count property, not proof of closure: only an exact `CLOSED_VERIFIED` read-back authorizes a closure-success claim. The existing bounded observation, history and plan lists remain in place; R3 activity aggregation itself has no explicit row limit in the inspected SQL and must be evaluated before hosted adapter exposure.

[R3 implementation, evidence, open findings and original A–G traceability](R3_SESSION_ACTIVITY_AND_RECONCILIATION_REPORT.md).
