# Learning analytics definitions

Apply inclusive `from` and exclusive `to` to committed frozen local dates. Provisional reporting conventions are local civil day, ISO Monday week, and calendar month. Return nominal bucket start and actual clipped bounds. A 366-day interval produces up to 54 weekly or 13 monthly buckets, and day grain has a 100-day cap. Bucket continuation follows the same revision contract. Weekly and monthly item counts are distinct inside each bucket and must not be summed as global unique counts.

| Quantity | Definition and scope |
| --- | --- |
| Newly introduced | Unique first item memberships, excluding unadjudicated import rows |
| Re-encounter | `ITEM_REENCOUNTERED` events and distinct keys in the bucket |
| Actual assessed | Committed review projection rows and distinct assessed keys. Count review flags separately from raw rows |
| Failure and lapse | Failed outcomes and counted-lapse flags as separate metrics. A failure is neither overdue status nor absent/assisted assessment |
| Forgetting per key | Raw failures, unique failed days, and separate current lapse count, mastery and stage. Meta gives total failures and distinct failed keys in the requested window |
| Errors | Genuine committed `ERROR_OBSERVED` occurrences and distinct stored groups. No inferred group taxonomy. Date-scoped responses expose excluded undated occurrence coverage |
| Sessions | Session openings by frozen start date and close events by their own frozen dates. Sum known stored session durations for sessions opened in the bucket and report covered sessions and total opened as components |
| Practice | Committed attempt totals and recorded assessment status counts. Preserve source, scope, medium, limits, recorded attempt type and counts of item-level evidence markers. Synthetic first exposure under an exact reference stays provisional |
| Mastery and stage | Current approved projection counts in L0–L3 and Stage 0–5 order, with separate unknown coverage. Report unsupported schedule rows separately |
| Due and overdue | Current state filtered at learner-local today in summary metadata, or explicit `as_of` for due retrieval. Due includes overdue. Overdue is strictly earlier. This filter never reconstructs historical state |
| Curriculum | Counts of stored completed, partial and no-evidence units and topics today. Missing progress rows do not establish completeness of the full curriculum |

A period with no qualifying events returns zero event counts. A duration sum remains null when all durations are unknown or no sessions exist. Retention and verified practice accuracy are null pending eligibility, same-day denominator and approved source/modality verification. Return supported counts and coverage. Do not derive a band, infer unseen status from paths, or convert text-only work to acoustic scores. The existing P03/P04 local fixtures do not certify an IELTS assessment or a production curriculum completion policy. [Approved D07/D08/D12](../p03-1/APPROVED_LEARNING_POLICY_V1.md)
