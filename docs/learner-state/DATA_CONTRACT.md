# P00 — Logical Data Contract (not physical DDL)

## Ownership and identity
All personal rows carry learner_id derived from authenticated identity, never trusted from model payload. Use UUID for session/attempt/event/error IDs and composite owner-scoped foreign keys or equivalent enforced ownership. Keep optional legacy_id and import_source_hash. Source references: repo identity, immutable commit SHA, source ID/path, unit/item/question ID, verification status and evidence locator as applicable. User-created material uses explicit user_material ID, never silently assigned a corpus prompt. Reused vocabulary identity = current `normalize(expression)|pos|sense_key` with escaped percent and pipe components; preserve authored sense and normalization version. Resolve legacy key differences explicitly.

| Entity | Grain / key | Required logical fields (nullable where evidence absent) |
|---|---|---|
| learner_profiles | learner_id | timezone, target_band, active_track, save_consent, consent_version |
| study_sessions | learner_id + session_id | opened_at, local_date, skill/type, source_ref, goal, status, current_item, next_action, closed_at, revision, environment |
| learning_items | learner_id + entry_key | expression, type, pos, sense_key, meaning_vi, first_studied_date, first_session_id, provenance |
| item_sources | learner_id + entry_key + source reference identity | immutable reference, evidence type |
| vocabulary_state | learner_id + entry_key | level, review_stage, last_outcome, last_review_date, next_review_date, review_count, lapse_count, last_advanced_date, revision, policy_version |
| learning_events | learner_id + event_id; owner stream sequence | event_type, contract_version, observed_at, local_date, timezone, received_at, session_id, payload, payload_hash, expected_revision, committed_revision, source_ref, policy_version |
| review_history (projection) | learner_id + event_id | entry_key, session_id, observed outcome, assistance, evidence, previous/new level/stage/due, policy_version |
| error_groups | learner_id + error_signature | skill, category, normalized error type, status, last_seen, retest_due, principle refs; counters derived |
| error_occurrences (projection) | learner_id + event_id | error_id, signature, session_id, attempt_id, learner answer/excerpt, verified correction if available, evidence ref, suspected/verified cause, remedy |
| error_retests (projection) | learner_id + event_id | error_signature, session_id, result, independent/new context flag, evidence, next_action |
| track_state | learner_id + track_id | current_unit_key, unfinished_item, revision |
| unit_progress | learner_id + track_id + unit_key | status, evidence item IDs, last_studied_date, next_action; completion from evidence |
| topic_progress | learner_id + topic_id | observed status and next action |
| practice_attempts | learner_id + attempt_id | session_id, skill, source_ref, scope, attempt_type, observed_at, duration, assessment_status, correct/total if valid, rubric scores if supported, limits |
| attempt_items (projection) | learner_id + attempt_id + item_id | submitted response excerpt, outcome, verification state, error linkage |
| import_batches | learner_id + batch_id | source fingerprint, reviewed manifest, result counts, conflict list, status |

P01 may consolidate tables if grain, relationships and guarantees remain explicit. A session can have many events, a word can appear in multiple sessions; `ITEM_INTRODUCED` vs `ITEM_REENCOUNTERED` events preserve daily membership; only first verified introduction contributes to unique new-word count. Use both session_id and date for recap. Do not flatten daily word lists into one text cell.

## Event types and application
`SESSION_OPENED`, `SESSION_PAUSED`, `SESSION_RESUMED`, `SESSION_CLOSED`, `ITEM_INTRODUCED`, `ITEM_REENCOUNTERED`, `ITEM_ASSESSED`, `ERROR_OBSERVED`, `ERROR_RETESTED`, `ATTEMPT_RECORDED`, `UNIT_PROGRESS_UPDATED`, `TOPIC_PROGRESS_UPDATED`, `TRACK_SELECTED`, `CONSENT_CHANGED`, `LEGACY_BASELINE_IMPORTED`, `CORRECTION_APPLIED`.

Event payload must be typed, bounded and validated. Source and evidence required for claims; unknown fields null rather than inferred. Session/attempt IDs cannot refer to other owners. A batch uses stable event IDs generated once by adapter; retries use identical canonicalized payload. DB checks consent, expected revisions, serializes affected aggregates, allocates sequence, records outcome, and commits ledger+projections together. No duplicate mutation on retry. Different payload with same ID = CONFLICT. Partial invalid batch = no commit. Events ordered by server commit sequence, not arbitrary client clock; imported baseline explicit, stale historical events quarantined for reconciliation. No silent retroactive replay changing previously scheduled reviews. Correct via authorized compensating event; policy version pinned for replay. Consent history and privacy operations are separately controlled, with no secrets in event payload.

## SRS compatibility and edge clarifications
Current repository: Levels 0 not_assessed/failed, 1 assisted, 2 recalled, 3 productive. Stages 0–5: 1/2/3/7/16/30 days. Initial introduction/assessment stage 0 due tomorrow; due L2/3 promotes one stage; early L2/3 leaves stage and due; L0 resets to stage 0, due tomorrow, increments lapse; L1 preserves stage and moves due to tomorrow if due, otherwise min(old_due,tomorrow). Same-day retest cannot increment review_count or promote; failure resets stage. Never reward copying/immediate echo; independent productive use requires new context.

Proposed explicit edge fixtures for P04 (do not silently change current rule):
- Introduction alone is not assessment: level=0, outcome=not_assessed, review_count=0, last_review_date=null; no lapse. First assessed event on a date increments review_count once, even if early or assisted; first assessment on introduction day does not advance stage.
- Following literal same-day retest rule, any later assessment on same local day cannot promote or increment count, even after earlier assisted assessment. Keep actual outcomes in history; first independent assessment can advance only if it is also eligible under same-day rule. If owner prefers advancement after assisted, explicitly revise policy and fixtures before implementation.
- Failure on same day resets stage/due; proposed lapse_count increments once per actual unique failed event, including retest, not once per retry. Not_assessed never counts as failure. For successful same-day retest, preserve prior schedule; update observed level/outcome from valid evidence. Stage 5 success due in 30 days.
- Use learner-local dates validated against observation time; UTC receipt time separate. Offline events out of order require reconciliation. No model-computed due date accepted as authoritative.

## Read contract (logical tools, names provisional)
`resume_session`, `get_due_reviews(as_of,limit,cursor)`, `list_studied_items(from,to,session_id,kind,cursor)`, `get_item_state(entry_keys)`, `get_open_errors(skill,limit,cursor)`, `get_recurring_errors(from,to,skill)`, `get_progress_summary(from,to,grain,skill)`, `get_attempt_history(skill,scope,cursor)`, `get_event_receipt(event_id)`. Mutations: `submit_learning_events(batch_id,events)`, `set_save_consent`, `import_preview`/`import_commit` (operator-authorized), `export_my_data` (owner). Return status COMMITTED/ALREADY_COMMITTED/CONFLICT/REJECTED/PENDING (PENDING client-side only unless durable queue proven), receipt/revision and pagination. No raw arbitrary SQL on learning API.

## Analytics definitions
Unique new items: first introduction date; reviewed unique items vs number of assessment events vs review_count (daily capped) are separate; due count snapshot as of a specific date; retention rate = independent recalled/productive outcomes / eligible assessed review events with denominator and same-day treatment declared; error frequency = observed occurrences, not group count; reading/listening accuracy only verified eligible items; report unseen/repeat separately; writing/speaking rubric estimates unofficial with unavailable dimensions null. Session counts distinguish started vs completed. Duration totals only from measured/reported values, coverage disclosed.

## P02.1B deployment and interface versions

Scope logical identifiers and receipts to the installation and the verified owner. Keep P01 v1 wire schemas, typed events, payload equality, revisions and receipt semantics. Record installation UUID, project ref, schema migration versions, accepted event versions, policy IDs, MCP interface version and release commit in owner-controlled deployment metadata. Use `tools/list` to discover deployed operations and `initialize` for transport negotiation. Read-only pilot operations are `health_check`, `get_my_profile` and `get_event_receipt`. Future commands retain write semantics and consent checks. [Universal MCP contract](p02-1/p02-1b/UNIVERSAL_MCP_CONTRACT.md)

## P03.1 approved semantics

The historical SRS proposals above are superseded for future `learning-policy-v1` events by [S01–S15 and their precedence](p03-1/SRS_TRANSITION_SPECIFICATION.md). The existing event and receipt shapes remain versioned. See the [approved policy](p03-1/APPROVED_LEARNING_POLICY_V1.md) and [session-end authorization and reporting contract](p03-1/SESSION_END_SAVE_CONTRACT.md) for the adopted identity, evidence, civil time, correction and lifecycle semantics.
