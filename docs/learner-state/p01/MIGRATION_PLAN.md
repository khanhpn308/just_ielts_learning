# Migration plan

## Draft order

1. `supabase/migrations/20261129023954_p01_learner_state.sql` creates private schema, versions, domains, typed storage, structural constraints, event shape checks and indexes. Supabase Auth must already exist. The only seed row is draft policy metadata.
2. `supabase/migrations/20261129023956_p01_learner_access.sql` adds the non-login worker proposal, grants, forced RLS, and the private invoker receipt helper. Apply both drafts before connecting any candidate runtime. Validate role ownership, absence of inherited grants and API exposure in P02.
3. `supabase/config.jsonc` is local-only CLI 3.4.0-compatible configuration. It pins PostgreSQL major 17 and disables seeding and the Data API. Use `npx --yes supabase@3.4.0 config validate --agent no` to validate it. [Supabase CLI config](https://supabase.com/docs/guides/local-development/cli/config)

Run both SQL drafts in filename order with failure immediately aborting each migration. The PostgreSQL runner uses its own throwaway Auth stub. Use that stub only on a disposable vanilla PostgreSQL instance. For P02, use genuine Supabase Auth and verify migration history and advisors in an isolated approved environment.

For a clean draft application failure, fix the draft and recreate the isolated database. Rehearse failure after the first migration before P02 approval. For a version already applied to a persistent database, issue a new forward migration. Add or expand, backfill with resumable checks, validate and only then contract. Stop writes before a breaking incident. Retain and inspect ledger, receipts and pending state before any rollback. Roll back application routing only after reconciling committed and pending events. Never overwrite canonical records with stale checkpoint defaults.

## Legacy preparation for P07

- Accept only owner-supplied local or private checkpoints. Take immutable private copies and prepare per-source fingerprints, manifest and reviewed mapping. Represent source categories, normalized path or private object alias, bounded record location and hash. Exclude raw transcripts, exports and credentials from manifests.
- Parse tracked examples as schemas only. Map curriculum tracks, current positions, completed evidence and unfinished lesson. Map vocabulary entry components, sources, known dates, levels, stage and counters as given. Preserve absent dates, counters, timing and observed progression as null. Do not reconstruct reviews based solely on a state snapshot.
- Map observed sessions, errors, practice and retests where evidenced. Use stable UUID mappings scoped to archive fingerprint and legacy ID or record locator. Use whole-source and per-record digests. Pause on normalization, source-key or live-state conflicts. Canonical source references and scoped legacy IDs must survive replay. `import_batches` records deduplication and review provenance.
- Review a read-only preview with row counts, obsolete fields, unresolved references and unknowns. Apply selected snapshots as typed events in dependency order. Preload source/catalog references, then tracks, sessions, items and attempts before dependent errors or state. Resolve any batch boundary and chunk recovery rules with P03/P07. Show write receipts, checked counts and hashes before marking a manifest committed. Re-import of an identical committed source returns prior outcome. Handle conflicting imports explicitly.
- Validate counts, due dates, revision and known state. Archive old records privately. Switch the current state adapter only after owner-approved gates.

## Backup and recovery for P07

Use a documented encrypted logical export with approved off-site storage and restricted access on Free. Supabase recommends routine logical dumps for Free projects. Capture a consistent snapshot across Auth identity mapping, learner storage, metadata versions and migration state. Verify what the current CLI dump includes and preserve required roles/Auth restore procedures separately. Never upload private dumps to the repository. [Supabase backups](https://supabase.com/docs/guides/platform/backups)

Rehearse restore into isolated infrastructure. Validate source mappings, owner isolation, event and projection counts/hash, due samples, revision continuity and receipt lookups. Preserve erasure markers outside any restoreable dump when required and reapply authorized erasures after recovery. Proposed backup cadence is weekly manual minimum with no more than seven days data loss, or daily with 24-hour RPO if proven. Proposed RTO is four hours. Owner approval and measurements are required.
