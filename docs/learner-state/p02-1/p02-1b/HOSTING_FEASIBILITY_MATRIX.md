# Hosting feasibility matrix

Documentation accessed 2026-11-29. Local and hosted observations have separate status.

| Criterion | A. Local MCP with optional tunnel | B. Supabase Edge Functions with project Auth | C. Project-owned maintained issuer plus MCP |
|---|---|---|---|
| Selection | Local development and baseline regressions | Preferred hosted candidate. Blocked pending strict hosted issuer, consent and database proof | Fallback evaluation if B fails |
| Interoperability | Loopback and Codex bearer verified. Optional OpenAI tunnel transport proven in P02.1A without learner data | Standard remote HTTPS and stateless Streamable HTTP documented. Actual clients untested | Use standard discovery and runtime registration mechanisms. Actual clients untested |
| Resource and data boundary | Local signed policy proof uses existing RPCs | Native JWT, verified Auth subject and scoped Supabase client. Verify signed audience/resource, permission and guarded RPCs | RFC 8707-capable issuer such as oidc-provider. Secure Supabase delegation and live revocation remain open |
| Laptop and availability | Local process must run. Tunnel adds owner runtime and control plane | Laptop can be off if hosted setup passes. Free pausing applies | Node/container service needs a verified free runtime with adequate availability and durable authorization state |
| Throughput and execution | Docker and loopback limits. Prototype has serial HTTP and fixed request bounds | 500K documented monthly invocations. Finite JSON fits the documented execution model by design. Measure timeouts and cold start during pilot | Provider-specific limits, cold starts and storage durability require evidence |
| Operations | Pinned Docker images, independent networks and env files | Native project HTTPS, project-owned credentials, project DB migrations and owner-hosted consent UI. Separate deploy/rollback of function and schema | Extra issuer/app lifecycle, persistence, keys, discovery and upgrades |
| Cost risk | Existing computer and observed tunnel pilot usage | Free quota, pause and plan limits apply. Keep a separate client cost classification | No verified zero-cost complete arrangement. Defer procurement and installation |

For B, use a maintained handler and test both supported protocol eras against actual clients. MCP 2026-07-28 defines stateless discovery and method/name request headers. Its client and server behavior requires a separate check from the 2025-11-25 handshake proof. [Current MCP specification](https://blog.modelcontextprotocol.io/posts/2026-07-28/)

For B, prefer one finite POST per JSON-RPC operation with JSON responses. Verify initialize, content negotiation, optional GET returning 405 when SSE is disabled, correct response for notifications, origin and protocol headers, bounded inputs and deadlines. Project URLs, gateway routing and client callback reachability require a pilot. Do not infer streaming or uptime from documentation. [MCP 2025-11-25 transport](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) · [MCP versioning](https://modelcontextprotocol.io/specification/versioning) · [Deploy MCP](https://supabase.com/docs/guides/ai-tools/byo-mcp) · [Edge limits](https://supabase.com/docs/guides/functions/limits)
