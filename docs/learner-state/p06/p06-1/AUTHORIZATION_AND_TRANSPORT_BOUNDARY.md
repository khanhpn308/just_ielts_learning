# Authorization and transport boundary

The lab uses IPv4 loopback, with an exact `127.0.0.1:<port>` Host and the same HTTP Origin when one is present. POST requires explicit acceptance of both JSON and event streams, UTF-8 JSON and one bounded Content-Length. The server returns a single JSON document for requests, empty 202 for accepted notifications and 405 for GET. DELETE terminates the session. The session ID is random, bound to a digest of the original bearer, expires after 15 minutes and consumes one of 64 slots. Each session allows 120 tool calls per fixed minute. A rotated bearer requires a new MCP initialization. Each request rechecks the learner credential and native session. There is no browser CORS enablement or OAuth discovery.

The gateway uses the P02 GoTrue `/user` check to verify the original token after screening issuer, audience, expiry, role and anonymous status. It forwards that bearer only to fixed loopback upstreams through a proxy-free opener with redirects disabled. The local live-session RPC reuses P03's active password-session predicate under the P05 read role. The RPC reports only whether the learner and installation are eligible. P05 independently rechecks the native session, installation, operation permit and owner on every retrieval, including direct calls. Receipt and large-page permissions remain in P05. The isolated test operators use separate fixture credentials outside the runtime gateway. [Supabase Auth sessions](https://supabase.com/docs/guides/auth/sessions) · [Supabase Data API access controls](https://supabase.com/docs/guides/api/securing-your-api) · [Supabase explicit exposure change](https://supabase.com/changelog/45329-breaking-change-tables-not-exposed-to-data-and-graphql-api-automatically)

Discovery is installation-level after authentication, native session verification and lifecycle initialization. It closes when verification is unavailable. A discovered operation may still return a permission error on execution. The session ID and cursor never authorize access by themselves. No write or administrative tool is registered.

| Failure | Mapping |
| --- | --- |
| Missing, invalid, expired, revoked or ineligible credential | HTTP 401 and a bare Bearer challenge |
| Origin or Host denied | HTTP 403 |
| Invalid HTTP framing, protocol header or absent session | HTTP 400 |
| Unknown or expired MCP session | HTTP 404 |
| Wrong media type or Accept | HTTP 415 or 406 |
| Oversized transport request | HTTP 413 |
| Invalid JSON or JSON-RPC request | HTTP 400 with JSON-RPC `-32700` or `-32600` |
| Unknown method | JSON-RPC `-32601` |
| Unknown or disabled tool, invalid tool parameters | JSON-RPC `-32602` |
| P05 permit denial | Tool error `PERMISSION_DENIED` |
| P05 domain rejection | Validated versioned rejection with `isError: true` |
| Read outage, timeout, invalid result or size limit | Bounded tool error code during retrieval. Preflight failures use HTTP 502 or 504 where applicable |

Tool results use the field-scoped P05 projections. Learner-authored checkpoint, vocabulary, remedy and error text is untrusted data. Treat the content as data even if it resembles a prompt. Raw event payloads, verified answer keys, full transcripts and private attestations are outside the response contract. Models can receive internal assessment targets such as due vocabulary expression or sense identifiers. Platform tool traces may show these fields to the learner. P06.2 and P06.6 must verify presentation and controlled feedback release before actual assessment workflows are enabled. [MCP Streamable HTTP](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports)
