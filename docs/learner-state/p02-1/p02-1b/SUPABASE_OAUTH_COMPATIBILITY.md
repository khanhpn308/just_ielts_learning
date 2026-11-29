# Supabase OAuth compatibility

Documentation checked 2026-11-29. Runtime proof pins GoTrue 2.199.0, Supabase PostgreSQL 17.6 and PostgREST 14.18. Treat hosted Auth as a separate implementation to verify.

| Feature | Evidence and decision |
|---|---|
| Code and PKCE | Local code/consent API exercised with S256. Metadata also permits plain. Require S256 enforcement at the public issuer. |
| AS and resource discovery | GoTrue serves local issuer metadata. The prototype supplies RFC 9728 path and challenge. Use the exact publicly reachable hosted metadata URL and verify issuer consistency. |
| Client registration | Supabase documents owner-created static clients and optional DCR. Local DCR deliberately tests admission and denial. Default hosted registration to owner-managed clients. When a client needs DCR or CIMD, verify support, callback validation and registry approval before learner grants. |
| Signer and identity | Local uses isolated symmetric secrets held by Auth and PostgREST. Require hosted asymmetric signing and published JWKS where documented for the OAuth server. Validate issuer, validated algorithm/key, expiry, Auth subject and live session. |
| Permissions | Supabase's stock OIDC scopes control identity claims. Application permissions require reviewed policy and RLS/RPC checks. Hooks add signed claims from operator-owned data. Top-level trusted claims and the live grant gate are tested locally. |
| Resource binding | Stock pinned OAuth has no usable request-derived, enforced resource binding for this deployment. Hook-based configuration provides a constrained read proof. Hosted authorization remains gated on RFC 8707 conformance. |
| Refresh and revocation | Validate refresh rotation, identity and resource preservation, session denial and revocation in both MCP and the database. Test hosted behavior separately. |
| Browser consent | Implement on a trusted operator-controlled HTTPS origin. Load verified authorization details, authenticate against the same Supabase Auth, display approved client and permission, submit explicit consent. Preserve callback state at the client. |
| SDK | Evaluate `@supabase/server` protected-resource and user middleware plus `@modelcontextprotocol/server` Streamable HTTP adapter. Supabase’s example documents `@supabase/server` 1.6.0 or newer for the middleware composition. Require application-specific resource and permission checks separately. Supabase management MCP stays outside the learning plane. |

Default to Supabase Auth conditionally. If the hosted issuer fails strict tests, evaluate a maintained project-owned issuer such as `oidc-provider` with RFC 8707. Require a verified Auth subject mapping and a supported least-privilege database path before selection. Preserve the zero-cost constraint. [OAuth flows](https://supabase.com/docs/guides/auth/oauth-server/oauth-flows) · [Signing keys](https://supabase.com/docs/guides/auth/signing-keys) · [Auth setup](https://supabase.com/docs/guides/auth/oauth-server/getting-started) · [MCP authentication](https://supabase.com/docs/guides/auth/oauth-server/mcp-authentication) · [Token security](https://supabase.com/docs/guides/auth/oauth-server/token-security) · [Deploy MCP](https://supabase.com/docs/guides/ai-tools/byo-mcp) · [Changelog](https://supabase.com/changelog.md) · [oidc-provider](https://github.com/panva/node-oidc-provider)
