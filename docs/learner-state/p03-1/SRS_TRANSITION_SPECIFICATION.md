# SRS transition specification

Part of [learning-policy-v1](APPROVED_LEARNING_POLICY_V1.md). P04 implements the deterministic reducer. Keep the historical [P01 draft fixtures](../p01/fixtures/srs-cases.json) and [P03 synthetic replay](../p03/REPLAY_AND_RECOVERY_REPORT.md) under their existing policy versions.

## Inputs and outputs

Reduce a validated observation and its frozen local date against the previous state for one owner and entry key. Use prior committed assessment identity, temporal order, and the set of already-counted local dates (from history or a projection with equivalent guarantees). Determine “first assessment” from actual recorded history and known baseline state, independent of the client-supplied assessment kind. Use the same input contract in commit and replay. Inputs include independently checked evidence, assistance, independence and context, schedule eligibility, immutable provenance, policy and commit sequence. Never read today's clock, the current profile timezone, or an adapter-computed due date during reduction.

For scheduled items, output Level, Stage, last outcome, last review date, next review date, review and lapse counters, last advancement date, policy ID and revision. Each genuine assessment adds one review-history projection with event identity, frozen local date, kind, timing, previous/new values and review/lapse count flags. Preserve evidence and policy via the canonical event link. Append history even when the schedule is unchanged. Introductions and encounters have separate ledger evidence and create no assessment rows. Commit ledger, state and history together. [Physical storage](../p01/SRS_STORAGE_AND_FIXTURES.md) · [Event contract](../p01/EVENT_CONTRACT.md)

| Outcome | Level | Minimum evidence |
| --- | --- | --- |
| `not_assessed` | 0 at initialization | Teaching, encounter or other observation without a valid assessment. P01 v1 excludes this outcome from `ITEM_ASSESSED` and review history. |
| `failed` | 0 | Actual unsuccessful assessment of the target. A missing response, copied answer or unsupported guess alone cannot establish failure. |
| `assisted` | 1 | Valid correct response with a hint, multiple choice, initial letters or other assistance. |
| `recalled` | 2 | Valid independent correct recall of meaning/form. |
| `productive` | 3 | Valid independent production in new context, with appropriate meaning, grammar and collocation. |

Stage intervals for 0 through 5 are `[1, 2, 3, 7, 16, 30]` days. Add calendar days to the observation's local date. A due date equal to that day is due. UTC receipt time has no scheduling role.

## Precedence

Apply gates 1–4 in order. For a genuine scheduled assessment apply the common accounting and the first matching schedule row. The schedule uses the prior state as of that observation.

1. **Request identity (S12).** After authentication and receipt-read authorization, return the original receipts for an exact committed retry, before checking current write consent or revision. Reject changed reuse of a batch/event identity. Resolve semantic repeats across clients by trusted observation identity before considering an event distinct. A proven duplicate creates no review history or projection change.
2. **Ordering and evidence (S14).** Require the current expected revision and valid event time/evidence and scope. Reject or route for reconciliation a late event that would precede relevant committed history. Equal UTC observation times within a scope use committed owner sequence. Compare UTC instants for chronology and frozen local dates for daily accounting. A newer receipt time cannot make an older conflicting observation eligible. Keep the original pending event and checkpoint. A legacy snapshot with unknown assessment provenance, counters or schedule needs explicit reconciliation before applying rules that depend on those unknowns.
3. **Initialization (S01, S02).** First introduction of an eligible scheduled item creates L0/`not_assessed`, Stage 0 and due at local date + 1. Set both counters to 0 and last review/advancement to null. An unscheduled introduction creates no scheduled state. Re-encounters retain the existing schedule and first membership.
4. **No assessment (S13).** An unassessed observation of an existing item leaves assessed state and counters intact and creates no assessment-history row. In particular, reject `ITEM_ASSESSED` with `not_assessed` under P01 v1. No credit for copying or immediate echo. An independently supported unassessed encounter can use the encounter event.

For every distinct valid scheduled assessment, set Level and last outcome from the observed result and last review date to its frozen local date. Increase review_count once per owner/entry key and local assessment date, including the first assessment, an early assessment, an assisted result or a failure. The count increments only when no earlier valid assessment for that item was counted on that local date (S08). Every distinct valid failure adds one lapse, including on the first assessment and later the same day (S10). Observed mastery may change even when the stage does not. Never infer a lapse from an overdue item.

| Order | Condition | Stage | Next review date | Rule |
| --- | --- | --- | --- | --- |
| 1 | Failed, including first or same day | 0 | Observation date + 1 | S03, S07, S10 |
| 2 | First actual assessment, even if delayed | 0 | Observation date + 1 | S03 |
| 3 | Assisted, including same day | Preserve | Observation date + 1 if due. Otherwise the earlier of the previous due date and tomorrow. | S06 |
| 4 | Independent success with an earlier assessment on that local date, including assistance | Preserve | Preserve | S09 |
| 5 | Independent success before due | Preserve | Preserve | S05 |
| 6 | Eligible independent success on or after due | Advance one stage up to 5 | Observation date + interval of the resulting stage | S04, S11 |

Set `last_advanced_date` only when the stage actually increases (S15). Reset, initialization and an eligible Stage 5 success leave the previous value intact. Classify review-history timing as `initial` for first assessment, `same_day` for a later assessment on an already-counted date, then `early` or `due` using the prior schedule. Overdue is included in `due`. Timing labels do not override the schedule rows. Preserve the observation's assessment kind in history and validate it independently of reducer timing. Use `unscheduled` only under a separately supported unscheduled assessment mapping. No general schedule or count policy for unscheduled patterns is approved here.

## Replay and verification

Replay by owner and committed sequence using the recorded policy and frozen observation data. Rebuild daily count membership as part of replay. If a controlled timezone change later produces the same calendar date again for an item, the same owner/entry/date count cap applies. Do not sort past observations by the new timezone or turn an old snapshot into a history row. Reconciliation of pending events around a timezone change belongs to the controlled settings workflow. Verify counts and normalized projection hashes for vocabulary state and review history as well as the existing P03 relations. Refuse unsupported policy versions and unresolved chronology. [Acceptance fixtures](POLICY_ACCEPTANCE_FIXTURES.md)
