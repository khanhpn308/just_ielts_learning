# Policy acceptance fixtures

Fixtures specify expected results for [learning-policy-v1](APPROVED_LEARNING_POLICY_V1.md). All examples are synthetic. They are inputs to future implementation tests, with no assertion that the runtime currently accepts them. Keep the historical [P01 fixtures](../p01/fixtures/srs-cases.json) and [P03 evidence](../p03/P03_IMPLEMENTATION_REPORT.md).

## Deterministic P04 vectors

Each row has an explicit prior state. A prior case ID means use its expected state and its history. Create distinct event IDs and monotonically increasing UTC instants within each date in chained rows, except for the stated exact retry or late event. Use `Asia/Ho_Chi_Minh` (+25200 seconds) and 12:00 local by default, adding a second for a subsequent observation that day. Authenticate, satisfy ordinary scope/revision checks and provide valid outcome evidence unless the row says otherwise. The first column is a stable fixture ID.

State tuple order is `(level, stage, last_outcome, last_review_date, next_review_date, review_count, lapse_count, last_advanced_date)`. A dash means null. History uses `timing/review_counted/lapse_counted`, with booleans as 1 or 0. Verify scope, event ID, policy, evidence link, prior/new Level/Stage/due and count flags in every new row. An unchanged state also means its SRS revision is unchanged.

| ID | Prior | Local date | Observation | Expected state | New review row | Rule |
| --- | --- | --- | --- | --- | --- | --- |
| R01 | None, new eligible item | 2026-11-29 | introduction | (0,0,not_assessed,-,2026-11-30,0,0,-) | none | S01,S02 |
| R02 | R01 | 2026-11-29 | recalled | (2,0,recalled,2026-11-29,2026-11-30,1,0,-) | initial/1/0 | S03,S08 |
| R03 | R01 | 2026-12-01 | productive | (3,0,productive,2026-12-01,2026-12-02,1,0,-) | initial/1/0 | S03 |
| R04 | R01 | 2026-12-01 | failed | (0,0,failed,2026-12-01,2026-12-02,1,1,-) | initial/1/1 | S03,S07,S10 |
| R05 | R02 | 2026-11-29 | productive | (3,0,productive,2026-11-29,2026-11-30,1,0,-) | same_day/0/0 | S08,S09 |
| R06 | R02 | 2026-11-30 | recalled | (2,1,recalled,2026-11-30,2026-12-02,2,0,2026-11-30) | due/1/0 | S04,S15 |
| R07 | R06 | 2026-12-01 | productive | (3,1,productive,2026-12-01,2026-12-02,3,0,2026-11-30) | early/1/0 | S05,S08 |
| R08 | R06 | 2026-12-04 | recalled | (2,2,recalled,2026-12-04,2026-12-07,3,0,2026-12-04) | due/1/0 | S04,S15 |
| R09 | R08 | 2026-12-07 | recalled | (2,3,recalled,2026-12-07,2026-12-14,4,0,2026-12-07) | due/1/0 | S04 |
| R10 | R09 | 2026-12-14 | productive | (3,4,productive,2026-12-14,2026-12-30,5,0,2026-12-14) | due/1/0 | S04 |
| R11 | R10 | 2026-12-30 | recalled | (2,5,recalled,2026-12-30,2027-01-29,6,0,2026-12-30) | due/1/0 | S04,S15 |
| R12 | R11 | 2027-02-01 | recalled | (2,5,recalled,2027-02-01,2027-03-03,7,0,2026-12-30) | due/1/0 | S11,S15 |
| R13 | R12 | 2027-02-01 | productive | (3,5,productive,2027-02-01,2027-03-03,7,0,2026-12-30) | same_day/0/0 | S09,S11 |
| R14 | R08 | 2026-12-05 | assisted | (1,2,assisted,2026-12-05,2026-12-06,4,0,2026-12-04) | early/1/0 | S06 |
| R15 | R08 | 2026-12-07 | assisted | (1,2,assisted,2026-12-07,2026-12-08,4,0,2026-12-04) | due/1/0 | S06 |
| R16 | R15 | 2026-12-07 | recalled | (2,2,recalled,2026-12-07,2026-12-08,4,0,2026-12-04) | same_day/0/0 | S08,S09 |
| R17 | R16 | 2026-12-07 | failed | (0,0,failed,2026-12-07,2026-12-08,4,1,2026-12-04) | same_day/0/1 | S07,S10,S15 |
| R18 | R17 | 2026-12-07 | distinct failed | (0,0,failed,2026-12-07,2026-12-08,4,2,2026-12-04) | same_day/0/1 | S08,S10 |
| R19 | R18 | 2026-12-07 | exact retry of R17 batch | R18 unchanged, R17 original receipts | none | S12 |
| R20 | R18 | 2026-12-07 | productive | (3,0,productive,2026-12-07,2026-12-08,4,2,2026-12-04) | same_day/0/0 | S09 |
| R21 | R20 | 2026-12-08 | unassessed encounter | R20 unchanged | none | S13 |
| R22 | R20 | 2026-12-06 | late independent success at current revision | R20 unchanged, conflict for reconciliation | none | S14 |
| R23 | R08 | 2026-12-06 | assisted | (1,2,assisted,2026-12-06,2026-12-07,4,0,2026-12-04) | early/1/0 | S06 |
| R24 | R11 | 2027-01-28 | productive | (3,5,productive,2027-01-28,2027-01-29,7,0,2026-12-30) | early/1/0 | S05,S11 |
| R25 | R09 | 2026-12-07 | assisted after due recall | (1,3,assisted,2026-12-07,2026-12-08,4,0,2026-12-07) | same_day/0/0 | S06,S08 |
| R26 | R25 | 2026-12-07 | recalled | (2,3,recalled,2026-12-07,2026-12-08,4,0,2026-12-07) | same_day/0/0 | S09 |
| R27 | R20 | 2026-12-08 | attempted `ITEM_ASSESSED` with `not_assessed` | R20 unchanged, invalid v1 payload | none | S13 |

Run commit and replay against each branch. Compare each projected state and all history rows, and verify no extra history/state mutation on retries, rejected events or plain encounters. Also verify no assessed mastery for a copied answer or immediate echo, and preservation of unknown legacy counters and review dates.

## Adapter, transaction and policy acceptance

Use the [P00 acceptance criteria](../ACCEPTANCE_CRITERIA.md) and the [session-end contract](SESSION_END_SAVE_CONTRACT.md) for the full gates. The examples below specify the additional policy assertions.

| ID | Policy / gate | Given and action | Expected |
| --- | --- | --- | --- |
| P01 | D06 / AC-09 | New learner uses Manual Save for a real attempt. Then assess again without another save or end request. | First authorized batch commits with verified receipts. Session stays active. Second observation remains pending. Standing consent defaults off. |
| P02 | D06, D14 / AC-01, AC-09 | With one current Reading session, exercise each of the four end requests in the contract and the equivalent “Let's call it a day” in clear lesson-ending context. | Resolve the same session and prepare only its observations. Commit required projections and verify closure while keeping an unfinished item and next action. |
| P03 | D06 / AC-08, AC-09 | Quote an end request as an example, finish an exercise only, have the model assert consent, or deny a required client confirmation. | No session-end grant and no session-end write. |
| P04 | D06 / AC-09 | “Kết thúc buổi học, đừng lưu” with Auto-save on. Existing authoritative session is ACTIVE and no write is in flight. | End current interaction with zero new events. Existing authoritative status, revision and receipts are preserved. |
| P05 | D06 / AC-08, AC-09 | Reuse exact intent with a different installation, session, initiating context, revision, payload order or out-of-scope event, or after expiry/revocation, before any batch commits. | No write. After a real commit exact retry can retrieve the original receipt with current receipt authorization. |
| P06 | D06 / AC-06, AC-07 | Atomic plan at revision 40 has a valid introduction, an invalid assessment, then closure. | Revision 40, no new receipts or projections, no closure. Required pending evidence preserved. |
| P07 | D06 / AC-06, AC-07 | Close plan starts at revision 40. Chunk 1 has 100 events and commits, with response lost. Chunk 2 has 1 event, then final chunk has 1 close event. | Recover exactly revisions 41–140. Withhold chunk 2 until verification. After successful later chunks verify revisions 141–142 and the closed checkpoint. If a conflict prevents a required commit, retain prefix receipts and open/paused status. A close before manifest completion is denied. |
| P08 | D05, D06 / AC-02, AC-06 | Introduce a known noun sense from source A. Re-encounter same identity and evidence-compatible source B. Replay the B observation from another client with the same trusted observation identity. Introduce distinct noun sense and verb sense. | Three item keys. The original item has two unique citations, one first membership and one B observation, with no retry-induced assessment or counter change. |
| P09 | D05 / AC-02 | Normalize JSON strings `"  ＢＡＮＫ\u00a0  "`, `"Straße"` and `" A%\u007cＢ "` with POS `noun` and sense `x`; propose a separate kind or unreviewed sense at the first key. | Keys `bank\|noun\|x`, `strasse\|noun\|x`, `a%25%7Cb\|noun\|x` (table backslashes are escapes). Withhold ambiguous merge. |
| P10 | D07 / AC-10 | Observe at `2026-11-28T16:59:59Z`, `2026-11-28T17:00:00Z` and `2026-11-29T00:01:00Z` in `Asia/Ho_Chi_Minh`. Receive all on Nov 30 UTC. | Frozen local dates Nov 28, Nov 29, Nov 29. For one scheduled item each date counts at most once. Changing its profile zone later preserves all three dates and counters on replay. |
| P11 | D07 / AC-10 | In `America/New_York`, observe at `2026-11-01T05:30:00Z`, then at `2026-11-01T06:30:00Z`. | Local date Nov 1 for both. Offsets −14400 and −18000. Two genuine observations in UTC order, one review count for a scheduled item that day. Reject a mismatched offset. |
| P12 | D08 / AC-04 | Two genuine occurrences match one confirmed group. Tutor suspects a cause, provides a verified correction and elicits immediate echo. A later independent new-context attempt passes. A subsequent genuine recurrence matches that group. | Keep both initial occurrences. Suspected cause remains unverified. Echo cannot resolve. Preserve supported retest. If the separately approved closure criteria resolve the group after transfer, recurrence reopens it and appends an occurrence. No automatic retest date. |
| P13 | D12 / AC-05 | Same Reading scope at a different commit with identical relevant content, a changed source whose mapping is unclear, S04 with no verified key and text-only Speaking. | First is repeat. Second is withheld from unseen/repeat metrics until reconciliation. S04 stays qualitative. No unsupported band, verified score or acoustic dimension. |
| P14 | D12, D14 / AC-01, AC-05 | Two units on different tracks. First has a subset of required evidence. Second topic was merely introduced. Close the first session. | First unit stays partial and retains exact unfinished checkpoint. Topic and unrelated track get no unsupported advancement. |
| P15 | D14 / AC-01 | Two eligible Reading sessions and one paused Writing session. Learner first asks to resume Writing, then asks to end “the Reading session” without identifying which. Continue the unfinished work of a previously closed session. | Resume exact Writing checkpoint. Present two Reading candidates and wait for selection. Continuing closed work creates a linked new UUID and preserves the old closure. |
| P16 | D09 / AC-14 | Try to correct an owned event using a session-end grant, then propose a compensation that changes downstream SRS dependencies. | First denied. Preserve the second as a separate proposal with target, evidence and reason. Automated execution remains disabled pending authorized, validated replay. |
| P17 | D06 / AC-09 | Ask to end a session containing a genuine attempt, hypothetical dialogue, credential, and a required observation with missing evidence. | Preview includes bounded genuine evidence and limitations. Exclude hypothetical and secret material. Keep required unresolved work pending or explicitly defer it with checkpoint preserved. No verified close for an incomplete required plan. |
| P18 | D06 / AC-06, AC-09 | Authorize Auto-save explicitly, commit a scoped observation, revoke the setting before a second new submission and retry the first exact request. | Initial committed event has standing consent provenance. Second write is refused under the old consent version. Retry returns existing receipts if permitted. Manual and session-end modes remain available. |
| P19 | D14 / AC-01, AC-06 | Repeat an end action after a verified close, then attempt to resume the same session UUID. | Return existing completion with its receipts and no appended closure. Reject reopening the CLOSED UUID. |
| P20 | D06, D14 / AC-01, AC-07, AC-09 | Learner explicitly ends a real session that has had no prior save. Trusted ingress has opening evidence and a stable local UUID absent from the authoritative store. | Authorize expected absence and atomically commit open, observed learning events and close for the same UUID. For an end request with no actual session, create no record. |
