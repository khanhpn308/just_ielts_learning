# Universal MCP retrieval interface

P06.1 publishes the P05 owner-scoped reads through a loopback Streamable HTTP endpoint at `/mcp/retrieval-v1`. The model and client contract contains MCP and P05 types. Supabase, GoTrue, and PostgREST are details of the local deployment. The administrative Supabase MCP connector has no role in retrieval.

| Layer | Version or representation |
| --- | --- |
| MCP protocol | `2025-06-18` |
| MCP tool interface | `retrieval-tools-v1` |
| P05 request and response | `selective-retrieval-v1` |
| P05 cursor | `p05-cursor-v1` |
| Transport | Streamable HTTP with single JSON POST responses and no standalone SSE stream |
| Tool result | Equivalent `structuredContent` object and serialized JSON in one text block |

The server returns its one supported revision during initialization, including when a client proposes an unsupported revision. The client must accept that negotiated revision before proceeding. Version support in the current MCP specification and in each client are separate. The local profile uses the June 2025 lifecycle, tool results and Streamable HTTP protocol. [MCP revision index](https://modelcontextprotocol.io/specification/versioning) · [June 2025 lifecycle](https://modelcontextprotocol.io/specification/2025-06-18/basic/lifecycle) · [June 2025 tools](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)

The P02 `/mcp` profile stays on its original gateway. It retains its three tools and text-only response envelope. Its profile contains `timezone`, `target_band` and `revision`. Its receipt accepts a top-level `event_id` and returns `event_id`, `batch_id`, `committed_revision`, `commit_sequence`, `payload_hash` and `received_at`. An absent profile or unavailable receipt is serialized as JSON null. P06.1 puts the P05 receipt ID under `filters.event_id` and returns the versioned P05 record collection. Choose an endpoint before discovery based on the contract the client expects. Both implementations query their versioned database functions and share the existing local learner authentication code.

The operation registry derives tools and input schemas from the committed P05 request schema. All reads pass through the existing P05 RPC. The gateway does not run a query, recompute a metric, infer progress, or issue a cursor. The only additional RPC returns a boolean for installation and native session eligibility.

## Pagination and recovery

Treat cursors as private opaque strings. Pass the returned cursor with the same operation, filters and limit. Keep each page's revision with its data. The database enforces the binding and returns `INVALID_CURSOR` for incompatible cursors. `STALE_CURSOR` includes the current revision and `refresh_required: true`. Start a separate snapshot explicitly when the caller requests a refresh. [P05 cursor contract](../../p05/PAGINATION_AND_SNAPSHOT_CONTRACT.md)

A P05 `BYTE_BUDGET_EXCEEDED` remains a domain rejection. A transport-level `RESPONSE_SIZE_LIMIT` means the response was not delivered. For a paginated first page, the caller can retry with a smaller explicit limit. For a continuation, use the original arguments and a client that can accept the full response, or explicitly start a new snapshot at a smaller limit. For an oversized exact item lookup, submit independently scoped lists of fewer exact keys. Keep the original failure visible. The gateway never changes a signed cursor query, truncates a record or drops a continuation.
