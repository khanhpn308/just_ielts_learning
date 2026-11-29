# SRS transition results

## Runtime method

Use the isolated GoTrue/PostgREST/PostgreSQL stack. Each fixture branch starts with its own committed session and vocabulary entry. The test preserves all approved fixture IDs and independently transcribed state tuples. PostgreSQL runs each observation through the authenticated submit RPC. Assertions cover the owner and state revisions, prior and resulting state, event/evidence linkage, ordered receipt metadata, timing, count flags and transaction outcome.

The approved calendar sequence reaches February 2027. The November 29, 2026 run moved its entire observation and expected-date sequence back 365 calendar days to keep ingress validation active. The shift preserves each month/day, elapsed day, month-end and year-end boundary in these vectors. The JSON retains the approved dates and the runner uses them directly once the entire sequence is in the past. Separate civil-time cases use their stated UTC instants, including February 29, the two New York fall-back offsets, the Vietnam and UTC midnight boundaries, and a repeated local date after an intervening date.

The checkpoint review compared all 27 JSON records field by field against the frozen Markdown. It independently checked the translated observation, last-review, due and advancement dates, all pairwise day differences, and the +07:00 offset on the original and translated dates. Initial, same-day, early and due classifications held, including the overdue cases R08 and R12. R19 reuses the original committed request. R22 retains its earlier observation time. All 27 vectors retain their semantics under this translation. The independent leap-day, DST and civil-time fixtures use their original instants.

## Individual results

| Fixture | Observation | Rules | PostgreSQL result |
| --- | --- | --- | --- |
| R01 | introduction | S01, S02 | PASS. Checked state and no history row |
| R02 | recalled | S03, S08 | PASS. initial, review 1, lapse 0 |
| R03 | productive | S03 | PASS. initial, review 1, lapse 0 |
| R04 | failed | S03, S07, S10 | PASS. initial, review 1, lapse 1 |
| R05 | productive | S08, S09 | PASS. same_day, review 0, lapse 0 |
| R06 | recalled | S04, S15 | PASS. due, review 1, lapse 0 |
| R07 | productive | S05, S08 | PASS. early, review 1, lapse 0 |
| R08 | recalled | S04, S15 | PASS. due, review 1, lapse 0 |
| R09 | recalled | S04 | PASS. due, review 1, lapse 0 |
| R10 | productive | S04 | PASS. due, review 1, lapse 0 |
| R11 | recalled | S04, S15 | PASS. due, review 1, lapse 0 |
| R12 | recalled | S11, S15 | PASS. due, review 1, lapse 0 |
| R13 | productive | S09, S11 | PASS. same_day, review 0, lapse 0 |
| R14 | assisted | S06 | PASS. early, review 1, lapse 0 |
| R15 | assisted | S06 | PASS. due, review 1, lapse 0 |
| R16 | recalled | S08, S09 | PASS. same_day, review 0, lapse 0 |
| R17 | failed | S07, S10, S15 | PASS. same_day, review 0, lapse 1 |
| R18 | distinct failed | S08, S10 | PASS. same_day, review 0, lapse 1 |
| R19 | exact retry of R17 batch | S12 | PASS. State and history unchanged, original receipts |
| R20 | productive | S09 | PASS. same_day, review 0, lapse 0 |
| R21 | unassessed encounter | S13 | PASS. State and history unchanged |
| R22 | late independent success at current revision | S14 | PASS. State and history unchanged, order conflict |
| R23 | assisted | S06 | PASS. early, review 1, lapse 0 |
| R24 | productive | S05, S11 | PASS. early, review 1, lapse 0 |
| R25 | assisted after due recall | S06, S08 | PASS. same_day, review 0, lapse 0 |
| R26 | recalled | S09 | PASS. same_day, review 0, lapse 0 |
| R27 | attempted `ITEM_ASSESSED` with `not_assessed` | S13 | PASS. State and history unchanged, invalid v1 assessment |

## Rule traceability

| Rule | Runtime fixtures |
| --- | --- |
| S01 | R01 |
| S02 | R01 |
| S03 | R02, R03, R04 |
| S04 | R06, R08, R09, R10, R11 |
| S05 | R07, R24 |
| S06 | R14, R15, R23, R25 |
| S07 | R04, R17 |
| S08 | R02, R05, R07, R16, R18, R25 |
| S09 | R05, R13, R16, R20, R26 |
| S10 | R04, R17, R18 |
| S11 | R12, R13, R24 |
| S12 | R19 |
| S13 | R21, R27 |
| S14 | R22 |
| S15 | R06, R08, R11, R12, R17 |

[Approved expectations](../p03-1/POLICY_ACCEPTANCE_FIXTURES.md) · [Machine fixtures](../../../supabase/p04/acceptance.json) · [Runtime test](../../../supabase/tests/p04_http.py)
