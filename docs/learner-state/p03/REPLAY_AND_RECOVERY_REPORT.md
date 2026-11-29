# Replay and recovery

## Verify before publishing

Run the isolated P03 runner. It stops Auth and REST, restores a consistent snapshot to `p03_recovery` and invokes [the replay script](../../../supabase/p03/replay.sql). The script checks the database name and synthetic deployment marker. It uses a single repeatable-read transaction with no learner clients connected. It rebuilds projections inside the clone and commits them only after verification.

1. Capture normalized row counts and SHA-256 hashes under UTC and a fixed date style. Sort canonical JSONB row text using the C collation.
2. Reject unsupported reducers or snapshots, missing or duplicate owner sequences, incorrect profile revisions, incomplete batch positions and nonconsecutive batch sequences.
3. Preserve provisioned fields and owner-scoped immutable metadata. Rebuild sessions, tracks, units, topics, learning items and citations, attempts and their items, and error observations/groups. Check the canonical event against its saved request, resolved source, original receipt timestamp, payload hash and expected revision.
4. Apply the same versioned projector to each owner's events in ascending commit sequence. Use frozen observation dates. Restore each owner's revision from its final sequence.
5. Force all deferred constraints. Compare full counts and hashes across the projection and canonical tables. Abort on any mismatch.

The operator script has no runtime grant. It verifies reconstruction in a disposable clone. Recovery of a corrupted authoritative deployment would need a verified source snapshot or independently approved manifest, review and publish controls. P03 does not implement selective production repair, corrected history, P04 schedule replay or P07 imported baselines.

## Observed results

Both replay transactions committed after matching normalized hashes and counts for 14 relations. The input held two owners, 318 events, 36 batches and two immutable source references. Each run reproduced two sessions, three track rows, one unit, one topic, one item with two source citations, two attempts with four submitted items, and one open error group with two occurrences. Owner revisions remained 316 and 2. The learner-facing database was refused. A deliberately modified checkpoint caused the verifier to roll back in the recovery database. Removing a canonical event from the disposable recovery database triggered the sequence-gap check.

## Handle uncertain writes

Query the original event receipt after a connection failure. An exact retry will either return recorded receipts or attempt the still-pending batch. Preserve IDs, order, revisions, source provenance and times. On a genuine stale conflict, retain the original pending observation for reconciliation before requesting fresh consent. An ambiguous timeout never justifies a different batch ID for the same action.
