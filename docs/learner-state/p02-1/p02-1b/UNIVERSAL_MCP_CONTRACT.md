# Universal MCP contract

## Discovery and read profile

The P02 read profile is `0.1.0`. The local server negotiates MCP versions through `initialize` and advertises available operations through `tools/list`. Only listed operations are eligible. MCP 2026-07-28 uses stateless discovery, per-request metadata and method/name header validation. Test that revision separately before advertising it. [MCP revision support](https://ts.sdk.modelcontextprotocol.io/v2/migration/support-2026-07-28) The read proof uses the three existing tool names and the same result text envelope as P02. The remote design adds versioned output schemas and structured content with equivalent text for compatible clients. The operation version is independent from the negotiated transport date and P01 event contract version.

| Tool | Input | Successful output |
|---|---|---|
| `health_check` | Empty object | `{"status":"ok"}` |
| `get_my_profile` | Empty object | null for absent profile, or object with IANA `timezone`, nullable numeric `target_band`, nonnegative integer `revision`. |
| `get_event_receipt` | Canonical lower-case UUID `event_id` | null for absent or foreign event, or P01 receipt projection with `event_id`, `batch_id`, `committed_revision`, `commit_sequence`, `payload_hash`, `received_at`. |

Require verified project learner, approved client and learner-read permission. The pilot parses only UTF-8 JSON objects, rejects duplicate keys and additional tool arguments, caps requests at 2 KiB and reads at most 16 KiB per upstream response. Read-only tool hints reflect actual behavior. No pagination applies to singleton tools. A future collection tool uses an opaque owner-bound cursor, stable sort, revision and bounded page. Default due page is 10, ordinary page up to 50, hard maximum 100 subject to a byte cap.

## Future operations

| Operation | Semantics |
|---|---|
| `get_learner_profile` | Retain `get_my_profile` as canonical. Avoid introducing a second tool for the same semantics. |
| `get_learning_roadmap`, `get_progress_summary`, `get_recent_vocabulary`, `get_due_reviews`, `get_recurring_errors` | Bounded, owner-scoped reads linked to authorized source IDs. List operations consume a bounded cursor and filters. |
| `start_session`, `resume_session`, `save_session` | Mutating lifecycle commands when committing opened/resumed/paused/closed events. An ordinary view of a checkpoint uses a read operation. |
| `submit_review`, `record_error`, `submit_practice_result` | Mutating typed P01 observations. Validate actual evidence, consent, owner revision and permissions before committing. |

Use P01 schema v1 for typed inputs and receipts. Generate stable intent event/batch IDs once, compare canonical payload on retry and return the existing receipt on an identical committed request. Reject changed payload or stale revision. Never treat disconnected client memory as a committed record. [Event contract](../../p01/EVENT_CONTRACT.md) · [Receipt schema](../../p01/schemas/v1/receipt.schema.json)

For the planned hosted interface, map malformed JSON, invalid request, unavailable method and invalid parameters to appropriate JSON-RPC errors. Use HTTP 401 with protected-resource metadata for missing or invalid bearer. Use 403 with a compliant insufficient-scope challenge for recognized tokens lacking permission. Use bounded service-unavailable responses when upstream fails. Domain writes return `COMMITTED`, `ALREADY_COMMITTED`, `CONFLICT` or `REJECTED`, with safe codes and no private payload echo. The legacy prototype maps invalid tool calls to -32602. Client-side pending state stays pending until receipt verification. Require caller confirmation according to the client and the shared save policy. [MCP authorization](https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization)
