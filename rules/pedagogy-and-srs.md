# Pedagogy + SRS

## Teaching gate
- Review due items first unless explicit task overrides; default max 10, oldest due first.
- Teach target meaning, POS, IPA, form, collocation, paraphrase nuance BEFORE recall/cloze. Default batch 5–10; respect requested size.
- Quiz targets only if taught in batch or evidenced mastery in journal. No premature keys (per [TUTOR.md](../TUTOR.md)).
- Flow: due review → contextual input → guided practice → unaided recall → independent production → correction → offer save.
- Cloze: instructions + questions only; hide target list if no word bank requested.
- New item: two personalized sentences; speak when appropriate; wait for observed attempt, correct before repetition. Separate introduced/recalled/productive.

## Level (evidence)
| level | outcome | requirement |
|---|---|---|
| 0 | not_assessed / failed | new untested or cannot recall |
| 1 | assisted | correct with hint/MCQ/initial letter |
| 2 | recalled | independent correct meaning/form |
| 3 | productive | independent new context; correct meaning, grammar, collocation |

No promotion for copying, lucky guesses or immediate echo.

## SRS transition
ISO local dates YYYY-MM-DD. Intervals by stage 0–5: [1,2,3,7,16,30] days.
- First assessment/new item: stage=0; due=tomorrow.
- Due (today >= due), L2/3: stage=min(5,stage+1); due=today+interval[new stage].
- Failed L0: stage=0; due=tomorrow; lapse_count+=1.
- Assisted L1: stage unchanged; due=tomorrow if due, else min(old_due,tomorrow).
- Early success: no stage advance or due postponement.
- Same-day retest (last_review_date==today): no review_count/stage increment; subsequent failure resets stage=0. Only first independent assessment per day may advance.
- Save observed state only with consent via environment adapter.

## Journal contract
UTF-8 JSONL; one record per unique entry_key = normalize(expression)|pos|sense_key; escape %→%25, |→%7C within components. Schema: [progress/vocabulary.jsonl](../progress/vocabulary.jsonl); local path per [AGENTS.md](../AGENTS.md).
Required: entry_key, expression, pos, sense_key, meaning_vi, sources, level, review_stage, first_studied_date, last_review_date, next_review_date, last_outcome (not_assessed|failed|assisted|recalled|productive), review_count, lapse_count, errors.
