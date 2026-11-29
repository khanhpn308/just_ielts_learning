# ADR-08 Independent self-hosted deployments

## Decision

The owner approved the distribution model. Ship versioned reusable artifacts through GitHub. Each learner operates their own project, OAuth registrations, MCP resource, keys and backups. Keep P01 owner boundaries and restrict each installation's data plane. Prefer project-hosted stateless Edge Functions. Introduce hosted Auth only when a tested issuer enforces RFC 8707 resource indicators, operation permissions and S256. Keep GoTrue as learner identity authority for the evaluated path.

## Rationale and alternatives

A central learner database or required shared authentication would add shared administrator access and a shared failure domain. Local MCP with optional tunnel meets local development needs and depends on an active runtime. A maintained per-installation external issuer is a fallback candidate with more components and an unresolved secure Supabase delegation path.

## Consequences

Move client instructions and configuration differences to adapters. Keep all event, consent, progress and SRS semantics shared. Operators handle independent upgrades and recovery. Keep the local GoTrue hook proof separate from the remote security decision. Reopen the issuer decision when a pinned provider passes the resource-indicator and direct database tests. [Change assessment](ARCHITECTURE_CHANGE_IMPACT.md) · [Hosting comparison](HOSTING_FEASIBILITY_MATRIX.md)
