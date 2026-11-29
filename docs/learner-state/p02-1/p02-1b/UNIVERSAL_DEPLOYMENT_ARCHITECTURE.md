# Universal deployment architecture

Each deployment has its own MCP resource URI, issuer, Auth subjects and PostgreSQL state. Multiple approved clients can authorize access to the same subject in one project. Store personal events in the project ledger and derive projections there. The maintainer publishes shared source and receives no runtime data or credentials.

| Layer | Hosted candidate | Local proof |
|---|---|---|
| Client | Eligible MCP client with exact endpoint and registered callback | Synthetic OAuth driver and existing Codex bearer regression |
| Ingress | Project-owned finite Streamable HTTP, TLS, origin validation and discovery | Two loopback listeners and a path-specific metadata document |
| Issuer | Per-project compliant OAuth issuer. Supabase Auth remains conditional | GoTrue 2.199.0 and an owner-configured signed application grant |
| Authorization | Verify issuer, resource, client, permission and live session. Check each data call again in PostgreSQL | GoTrue verifies bearer and live session. PostgREST checks signature and generic audience. RPC gate checks application resource, permission and live client session |
| Data | Restricted user-scoped RPCs calling shared business operations | P02 reads reused behind the guard. P01 personal tables stay private with forced RLS |
| Materials | Pinned authorized Git packages or selective material adapter | Local checkout according to [TUTOR](../../../../TUTOR.md) |

Keep the existing learning paths during development. A local stdio adapter may load an owner-controlled credential, or use the restricted loopback service. Secure MCP Tunnel is an optional OpenAI integration test mechanism. Finite JSON responses suit the preferred host. Long-lived SSE, persistent MCP sessions, writes and remote transport remain separate validations. [Identity](IDENTITY_AND_DEPLOYMENT_MODEL.md) · [MCP contract](UNIVERSAL_MCP_CONTRACT.md)
