# MCP tool contract

Call `tools/list` for self-contained Draft 2020-12 input schemas. The registry in `supabase/p06-1/contract.py` selects the operation-specific branch from the committed P05 request schema and resolves local references before publishing. The gateway sets the P05 version and operation and posts a single `request` property to `/rpc/retrieve_v1` with `Content-Profile: ielts_p05_api`.

| Operation | Main inputs |
| --- | --- |
| `get_due_reviews` | Optional as-of date and overdue-only flag |
| `get_item_state` | Required exact lexical keys |
| `list_studied_items` | Optional lexical keys, activity, period or date range, session, source and kind |
| `get_recent_vocabulary` | Optional activity, period or date range, session and source |
| `get_review_history` | Optional lexical keys, date range, session and source |
| `get_frequently_forgotten_items` | Required date range |
| `get_open_errors` | Optional skill, date range, session and source |
| `get_recurring_errors` | Required date range, with optional skill, session and source |
| `get_error_history` | Optional exact group, skill, date range, session and source |
| `get_my_sessions` | Optional skill, status, exact source and date range |
| `get_session_summary` | Required exact session UUID, with optional skill and source |
| `get_learning_roadmap` | Optional section and compatible track or topic selector |
| `get_progress_summary` | Required date range with optional day, week or month grain |
| `get_attempt_history` | Optional skill, scope, date range, session, source, recorded attempt type and exact attempt |
| `get_my_profile` | Empty arguments or empty filters |
| `get_event_receipt` | Required exact event UUID |
| `health_check` | Empty arguments. Confirms the authenticated local connection |

Use `filters` for operation filters. Paginated calls accept the separate `limit`, `large_page` and `cursor` properties. P05 applies its default limits, and values between 51 and 100 require both `large_page: true` and the owner's permit. Exact item, session, profile and receipt reads omit pagination fields. Validate lowercase canonical UUID strings and exact escaped lexical keys. Each lexical key has a 1,000-byte UTF-8 limit with at most 20 keys. Date windows use inclusive start and exclusive end, up to 366 days, with a 100-day cap for daily progress buckets. P05 resolves relative days in the learner's stored zone. [P05 request schema](../../p05/schemas/v1/request.schema.json) · [P05 retrieval contract](../../p05/RETRIEVAL_API_CONTRACT.md)

The gateway validates each result against the P05 response schema and checks operation, counts, page limits, byte budget, continuation shape, resolved filters, metadata and applicable exact record IDs. It preserves all accepted P05 fields and domain rejections. A scope with zero matching records can be returned only after a successful authorized retrieval. [P05 response schema](../../p05/schemas/v1/response.schema.json)

| Boundary | Ceiling |
| --- | ---: |
| HTTP POST request body | 40 KiB |
| Compact UTF-8 inner P05 request | 32 KiB |
| PostgREST response | 64 KiB |
| Validated compact P05 result | 64 KiB globally and the applicable operation's 16, 32 or 64 KiB budget |
| Final serialized JSON-RPC envelope | 200 KiB |

P02's original caps are 2 KiB request and 16 KiB upstream response. P06.1 counts encoded bytes, including JSON escaping. In the worst case the text fallback doubles the existing compact JSON bytes before adding the structured copy, giving at most 192 KiB of data plus a bounded envelope. The extra capacity covers the 128-byte correlated ID and fixed JSON-RPC fields. The server serializes and measures the final message before sending it.
