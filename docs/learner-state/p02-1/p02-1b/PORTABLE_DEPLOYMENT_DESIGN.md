# Portable deployment design

## Layout

Retain `supabase/migrations/`, `supabase/tests/`, `supabase/p02/` and `supabase/p02-1/`. Keep trial files in `supabase/p02-1/p02-1b/`. Event schemas already live under `docs/learner-state/p01/schemas/v1/`. Shared Tutor, rules, principle indexes, curriculum and source records retain their existing paths. The repository has neither a root `skills/` directory nor a `learner_state/` implementation. The routed skill index identifies actual sources.

When hosted implementation is approved, add `supabase/functions/mcp/` and an authorization UI under an appropriate `supabase/auth/` or UI package path. Put engine code next to reviewed transaction functions or a later `learner_state/engine/` module when P03 needs it. Move validated setup steps to `docs/installation/` and add `adapters/<client>/` only as actual configurations and instructions are needed. P07 owns installation scripts.

## Installation workflow

1. Obtain an authorized copy. Pin the release commit and verify manifest and migration versions. Review the license for each separate material package.
2. Create an independent Supabase project in the chosen region. Check plan, availability, signing configuration and deployment identity. Keep admin access outside the tutor.
3. Validate the installation UUID, project ref, canonical endpoint, metadata URL, exact issuer and key origin. Keep values project-local. Use HTTPS for public components and a project publishable key where the client SDK requires one.
4. Apply reviewed migrations in order. Verify role memberships, exposed schemas and forced RLS. Expose only guarded RPCs after smoke tests. Keep `learner_private` off the Data API.
5. Deploy approved MCP and consent UI artifacts after resource and issuer conformance review. Validate discovery, origin, timeouts, clean logs and fail-closed responses.
6. Create a verified Auth learner and a corresponding profile through owner-controlled setup. Keep public and anonymous sign-up disabled.
7. Register an eligible client using its exact callback. Approve only the named subject, resource and permissions. Store client secrets in the client's approved credential mechanism.
8. Sign in to the same project and authorize. Verify own profile, expected fixture or receipt, direct-RPC permission checks and negative cross-owner and cross-project cases before enabling learning.

Use the [owner checkpoint](OWNER_SETUP_REQUIREMENTS.md) for the hosted dependency gate. The current proof has no hosted function bundle, consent UI, install manifest schema or remote migration.

## Upgrades and recovery

Use an owner-reviewed ordered migration plan and record checksums and compatible schema, event and interface versions. Backup before upgrades. Rehearse restoration in an isolated project, including data owners, receipts, schema state, RLS and fresh Auth grants. Rekey credentials when restoring to a distinct trust boundary. Reconcile outstanding events by stable IDs after interruption. Retain versioned policy data for replay. Restore application code only when compatible with the applied schema and proceed with reviewed forward patches for database failures.

Keep local environment files and CLI metadata outside version control, use owner-managed secrets and record revocations/rotation without secret values. [Free backup guidance](https://supabase.com/docs/guides/platform/backups) · [Supabase CLI](https://supabase.com/docs/reference/cli/introduction) · [Database migration guide](https://supabase.com/docs/guides/deployment/database-migrations) · [Data API security](https://supabase.com/docs/guides/api/securing-your-api)
