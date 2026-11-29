# Restricted gateway design

Codex sends a learner JWT to a loopback Streamable HTTP endpoint. The gateway checks GoTrue and forwards only fixed RPC names and a bound UUID to internal PostgREST. PostgREST sets the JWT-derived role and subject for each transaction. The private tables stay outside the exposed schema.

| Operation | Request | Return |
| --- | --- | --- |
| `health_check` | Empty object | Authenticated gateway status. Does not check database health. |
| `get_my_profile` | Empty object | One profile's timezone, target band and revision, or null. |
| `get_event_receipt` | One canonical UUID `event_id` | One typed receipt or null for missing or other-owner IDs. Raw event payload and owner UUID stay private. |

The gateway uses a 2 KiB body limit, a bearer size limit, duplicate-key rejection, bounded upstream reads, socket and upstream timeouts, origin checks, fixed request paths, and generic errors. The SQL functions use primary keys for single-row queries. PostgREST's row limit adds a local constraint. There is no learning write operation. The two synthetic records are seeded by the operator only.

| Mechanism | Security and effort | Cost and client implications |
| --- | --- | --- |
| Narrow HTTPS business API | Verified user JWT, schema validation, transaction context, explicit routes. Requires hosting and a client adapter. | Loopback is free. Hosted cost and quotas depend on provider. Codex can use a local adapter. Web ChatGPT custom tools require a supported app mechanism. |
| Supabase Edge Functions | User-scoped JWT verification and RLS are supported. Review platform keys and whether direct RPC is independently safe. | Potential hosted Free option within quotas. HTTP endpoint alone does not register a tool in either client. |
| PostgREST RPC | Suitable for named typed operations. Grant carefully, keep private tables outside exposed schemas, avoid arbitrary SQL. | Low moving parts on Supabase Free within quotas. An MCP or app adapter is still needed for discovery. P02 keeps it internal. |
| Custom MCP | Discovery and call boundary over the same business operations. Remote use requires supported client authentication, routing and operational controls. | Demonstrated locally with Codex. ChatGPT remains gated on remote connectivity, auth and eligibility. Hosted Free feasibility remains unmeasured. |
| Responses API remote MCP or a separate application | Supported for an application with its own Auth and tool configuration. Requires separate application and user experience. | API usage and hosting costs are distinct from the existing ChatGPT Project. |
| Supabase management MCP | Administrative operations and SQL tools are available. Excluded from the learner runtime. | Project scoping and read-only mode are operator controls. They supply no verified learner-bound business interface. |

This prototype selects a minimal local custom MCP endpoint and two internal RPCs. The standard library avoids extra dependencies. Hosted TLS, OAuth audience and resource binding, rate limits, telemetry policy and availability are deployment prerequisites. [Data API grants](https://supabase.com/docs/guides/api/securing-your-api) · [Edge Functions auth](https://supabase.com/docs/guides/functions/auth) · [Edge Functions pricing](https://supabase.com/docs/guides/functions/pricing) · [Supabase plans](https://supabase.com/pricing) · [PostgREST v14 authentication](https://docs.postgrest.org/en/v14/references/auth.html) · [Custom MCP on Supabase](https://supabase.com/docs/guides/ai-tools/byo-mcp) · [MCP transport](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) · [Responses API MCP](https://developers.openai.com/api/docs/guides/tools-connectors-mcp)
