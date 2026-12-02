# SRS_ALGORITHM — deterministic file policy v1
Normative BR register: SRS_POLICY.md. Pure reducers take prior state, validated typed evidence, frozen local date, policy version, committed sequence and prior counted-date membership. No model-generated due dates or wall-clock inside reducer. Date arithmetic uses civil dates; at most one stage advance per item/local date even on repeated dates after timezone change. Ledger/replay uses committed ordering and explicit time evidence. Distinguish observed assessment from policy transition.

## Common gates
Exact save/observation retry returns existing receipt; changed reuse rejects. Unanswered/interrupted is not_assessed, intentional unknown skip failed. Guided correction/repetition and incidental encounter never advance schedule. Targeted introduction schedules tomorrow at stage0; supplemental related item is unscheduled. Self-declared known excluded unless review requested. Verification gate >=4/5 on five questions; grade each independently; only correct adequately independent evidence can raise level; no credit for untested item. Keep all genuine assessment rows, count distinct item/day once for unique review. Never mark unrelated error as target failure. Correct spelling if spelling target; meaning-only minor misspelling may still recall, with linked error. No leakage; copied/guided answers not independent.
Use first qualified assessment date/outcome, date-membership and first assessment for that local day; do not infer from last date alone. Record assessment and error evidence once, update linked projections separately.

## Lexical
L0 unassessed or failed distinguished by last outcome; L1 assisted; L2 independent recall of form/meaning; L3 novel independent accurate production. Stage 0..5 intervals [1,2,3,7,16,30]. Mastered phase 1..3 intervals [60,90,180].
Assessment transition order:
1. Valid failed: L0, ordinary stage0, due D+1, exit mastered, reset streak, assessment_lapse +=1.
2. First valid success: set demonstrated level, stage0 due D+1. No advancement on first assessment day.
3. Assisted: level=max(existing,1), retain stage, set due to D+1 if overdue or min(old_due,D+1) otherwise; require independent verification when existing L>=2. Reset Mastered-entry streak. Mastered retains phase, no extension.
4. Independent: raise to evidenced level if higher. Implementation interpretation: lower-demand recalled does not disprove L3, so retain L3 and flag productive verification; for mastered recalled specifically BR-049 applies. Explicit failure is the downgrade trigger aside from decay. Clear verification only with sufficient independent evidence (productive if that is required).
5. If first assessment of D assisted, first-ever assessment was D, any earlier valid failure on D, or already advanced D, no stage extension. Failure on D blocks subsequent advancement (conservative technical interpretation; recovery can restore level). Otherwise independent success early/due/overdue advances one ordinary stage capped5, due D+interval(result). Stage5 capped success reschedules 30 days even without stage increase, at most one schedule extension/day. Record last advancement only when stage increases; track last_extension_date separately. 
6. Mastered entry: reaching stage5 is not one of two additional checks. Require two consecutive independent productive assessments on distinct dates on/after prior scheduled due, with L3/stage5. Assisted/failed/recalled breaks entry streak; early productive does not count and does not break streak. For stage5 early success normal reschedule applies. On second qualifying due productive, enter phase1, due D+60. Mastered productive advances phase (cap3), due D+90/180/180; implementation interpretation: early productive may extend by normal early-review rule, once/day. Mastered recalled/assisted retains phase, no extension; mark productive verification; assisted uses earlier-due rule above.
7. Assessment changes the cycle (even nonextending verification uses existing due); drop unapplied decay from previous cycle BR-141. Already committed decay remains history; apply fresh evidence to actual current state. For an assessment retaining an overdue due, avoid retroactive decay by new anchor max(D, retained_due), freeze current interval; do not change displayed overdue due just to reanchor. Reencounter/guided/not_assessed do NOT suppress decay. 

## Daily decay
For cycle anchor A, frozen interval I, as_of civil date T: elapsed=max(0,(T-A).days); due thresholds k*I (k>=1). Compute eligible decrement count min(level_at_anchor, floor(elapsed/I)) minus already applied, floor at 0. Each decrement is a separate deterministic event with ID derived from policy/store/item/cycle/ordinal, effective_date=A+k*I and actual recorded_at/sequence; no duplicate on missed-run catchup. If ordinary, decrement level and stage each once, minimum zero; if level becomes zero stage0 and stop. If Mastered first decrement exits mastered, ordinary stage5, decrement Level once; later decrements use frozen long interval and ordinary stage loss. Keep original due; set verification. Reset entry streak. Increment decay_lapse per actual Level decrement, not per job invocation. If current Level=0 no decay. Same mechanics for grammar G-level; long-term grammar first decay exits to ordinary terminal stage, subsequent ordinary decrement (technical interpretation). Do not decay error group. Daily run checks current committed cycle; assessment superseded cycles never retroactively receive events. If daily maintenance commits while learner session open, save recomputes against new HEAD; already committed transitions retained; chronological evidence conflict surfaced, not silently rewritten. Dates of missed thresholds are historical policy-effective dates, not observed failures. At equal-day threshold, whichever validated publication commits first wins per BR-141; document actual sequence.

## Grammar
G0..G4; G1 correct explanation/recognition, G2 demonstrated application (guided allowed), G3 independent use, G4 three consecutive qualifying independent correct uses across three distinct sessions, failed resets streak. Multiple successes same session count once; only valid evidence counts. Higher G stays on easier successful exercise, verify at appropriate level. Explicit failure reduces one G-level minimum G0, resets stage0 tomorrow, exits long-term, records actual error when present. Intervals [1,3,7,14,30,60], terminal G4 plus stage5 enters long-term phase1 90 days on next eligible independent application; phase2 180 and cap. Entry timing is technical interpretation of BR-077 (require eligible advancement, not automatic extra evidence). G4 simple MCQ no extension; other assisted schedule as common rule; independent early/due eligible advancement and same-day/first rules identical to lexical. Daily decay as above. G4 is distinct from long-term phase.

## Error review
One stable error group by underlying classified issue and target, separate occurrences. Detected initially due tomorrow stage0; immediate correct repair -> Corrected (guided). First independent correct novel context -> Practising even if no intermediate guided repair; second consecutive distinct local-day success -> Resolved. Actual failure/recurrence resets streak/stage0 tomorrow; after Resolved -> Reopened, recurrence_count increments once per distinct actual occurrence after resolution (subsequent actual occurrences still stored; recurrence counter counts new reopening, separately track occurrence_count). Unresolved repeat -> Detected or Reopened as appropriate. Technical interpretation: corrected/reopened status may return to Corrected after repair; only independent success counts toward resolution. Common scheduling before resolution, intervals [1,3,7,14,30]. On entering Resolved use 30-day phase1; qualifying independent successes extend 60,90,180 capped, once/day and early allowed. Assisted retains status/phase, no extension, due no later tomorrow; no lapse/recurrence from time alone. Overdue sets verification priority (derived from as_of). Link grammar/lexical evidence where applicable, never double-count original occurrence. 

## Scheduling pseudocode
```text
apply(event, state, history):
  verify_identity_evidence_policy(event)
  if exact_retry: return previous_receipt
  if introduction: initialize_if_eligible()
  elif encounter/guided/not_assessed: record_only()
  elif valid_assessment:
    close_previous_pending_decay_cycle_without_backfill()
    evaluate_domain_specific_transition()
    apply_day_gate_and_schedule()
    open_new_cycle_if_scheduled()
    append_actual_assessment_and_transition()
  elif authorized_decay:
    verify_current_cycle_threshold_and_ordinal()
    apply_one_level_decrement_and_append_policy_event()
  elif correction: replay_affected_history_with_versioned_correction()
  return new_state, history_rows, affected_index_keys, metric_deltas
```
All defaults above are implementation interpretations, not new BRs; cover in fixtures and report them before production qualification. Preserve prior policy during migration/replay; no historical rewrite by new algorithm without approved migration.
