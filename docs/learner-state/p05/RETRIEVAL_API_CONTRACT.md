# Retrieval API contract

POST `/rpc/retrieve_v1` with `Content-Profile: ielts_p05_api` and a verified learner token. Send one `request` object with version `selective-retrieval-v1`, an operation name, optional filters and, where applicable, page arguments. The request cap is 32 KiB for the inner JSON. Filters are allowlisted per operation. Date ranges are half-open `[from,to)`, require both bounds, and span at most 366 calendar days. Dates, UUIDs and keys are sent as strings. Exact key arrays accept 1–20 distinct keys, each up to 1,000 UTF-8 bytes. Reject unsupported fields, operation names and filter combinations at the RPC. [Request schema](schemas/v1/request.schema.json)

| Operation | Filters and result |
| --- | --- |
| `get_due_reviews` | Optional `as_of` and `overdue_only`. Return identity and SRS state. Return inclusive due and strict overdue counts in `meta`. |
| `get_item_state` | Required `entry_keys`. Return a record for each requested key, including `found:false` for absent or foreign keys, `item`, and nullable `srs`. Preserve historical normalizer IDs and mark unsupported schedules. |
| `list_studied_items` | `period`, `from/to`, exact `session_id`, `source_ref_id`, `kind`, `entry_keys`, and `activity`. Default activity `introductions`. `encounters`, `assessments`, and `source_links` return different observation or link records. Known legacy membership without a canonical intro is labeled `unverified_legacy`. |
| `get_recent_vocabulary` | Same query as `list_studied_items` with fixed vocabulary kind and no key array. Both operations default to today when neither an exact session nor a date filter is supplied. `period` accepts `today` and `yesterday`. |
| `get_review_history` | Optional exact keys, dates, session and source. Return assessment event references, frozen instant/zone/offset/local date, outcome, timing, prior and resulting level/stage/date, flags and policy. |
| `get_frequently_forgotten_items` | Required dates. Return failed attempts and unique failed days per key, with current lapse, level and stage. Meta includes total raw failures and unique failed items. |
| `get_open_errors` | Optional skill, dates, session and directly recorded source. Return open, retest-due or unknown groups, filtered occurrence counts, date bounds, remedy and latest stored retest if available. |
| `get_recurring_errors` | Same filters with required dates. Return groups with at least two genuine matching occurrences, independent of current group status. |
| `get_error_history` | Optional group, skill, dates, session and directly recorded source. Return occurrence, attempt/item, source and event references, suspected and verified cause separately, principles and remedy. |
| `get_my_sessions` | Optional skill, source, dates and `status`. Default `candidates` includes active and paused sessions and closed sessions with unfinished work. Individual statuses and `all` also supported. |
| `get_session_summary` | Required exact session UUID. Optional skill and source. Return saved checkpoint, source reference, duration and scoped counts. Use item, review, error and attempt queries with the same UUID for details. No continuation link has been established. |
| `get_learning_roadmap` | `section` selects `tracks` (default), `units`, or `topics`. Optional track filter for tracks/units and topic ID for topics. Return saved progress and evidence counts, without static curriculum content. |
| `get_progress_summary` | Required dates and optional grain `day`, `week` or `month` (default). Day grain accepts up to 100 days. Return bucket records, with current-state metrics in `meta`. |
| `get_attempt_history` | Optional attempt UUID, skill, scope, dates, session, source and recorded attempt type. Return stored classification, dates, duration, verification/limits, evidence coverage counts and event references. Withhold unsupported grades. |
| `get_my_profile` | No filters. Return timezone, target band, active track and revision. The older P02 profile remains on its original envelope. |
| `get_event_receipt` | Required event UUID and current receipt permission. Return historical P03/P04 receipt fields and policy version. Missing and foreign references both return zero records. |

An OK response contains revision, resolved filters, timezone, sort, byte budget, applied limit, record count, total matching count, continuation and operation metadata. `total_matching` is the whole filtered result before the cursor. Exact key lookup counts requested key slots. Exact session/receipt and profile are singletons inside the same response envelope. SQL permission failures surface as authentication or authorization errors. Input parsing, unsupported operation, limit violations and cursor problems use safe domain codes. Stale revision errors supply the current revision and `refresh_required:true`. [Response schema](schemas/v1/response.schema.json)

P06 owns the MCP tool schemas and routing. Retain the logical operation names and map arguments to this envelope. P05 uses PostgREST and does not change the existing MCP discovery profile. [Universal MCP contract](../p02-1/p02-1b/UNIVERSAL_MCP_CONTRACT.md)
