# Progress Engine design

## Use the canonical PostgreSQL stream

Submit an ordered P01 v1 batch through the isolated P03 PostgREST schema. Resolve ownership through the authenticated session in the same installation. A non-login function owner runs with forced row-level security. The existing P02 runtime and P02.1B OAuth path keep their read contracts and grants. The P03 migration ships with no runtime execute grants, fixture policy, source claims, or consent grants. Only the synthetic runner installs them.

Keep learner-produced excerpts bounded. Store source metadata and the exact ordered request in PostgreSQL. Resolve the supplied source envelope against a trusted owner-scoped reference and its scope for practice and progress. Return receipts and bounded status codes. The write response contains no source text, answers, or learner response excerpts. Session reads return that learner's bounded checkpoint fields.

The synthetic fixture operator represents the trusted observation and consent issuer. Validate the exact request using the local P01 JSON Schemas with formats enabled before issuing an intent. Record only observations the trusted issuer has independently verified for the fixture. PostgreSQL independently checks the request representation, the exact intent, ownership, source references, admissible scope, prior observations and projector invariants. Without a trusted issuer an AI client's structurally valid evidence establishes nothing. No production evidence issuer ships in P03. Source references and their scope are pre-resolved, so PostgreSQL performs no network work while holding the owner lock.

## Preserve exact checkpoints

Open requires an explicit unused session UUID. Pause an active session and resume a paused session. Close an active or paused session on explicit intent. An unfinished closed checkpoint retains its current item and next action. Clearing a previously recorded current item on close requires a submitted response for that item in the same session and source. Continue that work in a new explicitly chosen session, pending an approved reopen policy. Preserve checkpoint fields omitted by an update. An explicit null in a nullable field follows the v1 schema. Measured duration stays unknown when absent and cannot exceed observed elapsed time or regress within a session. Session revision refers to its last lifecycle event's committed revision.

Use `get_my_sessions` with a session UUID when supplied. Without one, return up to 20 active, paused or closed-with-unfinished records by descending session revision and then UUID. An explicit lookup can return any owned session. Return an empty list for unknown or foreign sessions. Only a paused session has `can_resume=true`. Neither the read nor the write operation chooses a session on the learner's behalf.

## Preserve civil time

Use the profile's provisioned IANA timezone, the observed UTC instant and the actual offset at that instant. The server rejects inconsistent local dates, offsets and future observations. A later observation in the same session, item, error group, track selection stream or unit/topic projection cannot be displaced by an earlier timestamp. Equal timestamps use the owner commit sequence. A new independent scope may submit older actual evidence if the fixture issuer can attest it and its revision is current. Keep stale or uncertain submissions in the adapter's private pending state for reconciliation, preserving their original IDs and times. Replay consumes the frozen historical fields and never validates them against a changed profile timezone.

## Hand off to P04

Define the future contract as `reduce_assessment(event_v1, prior_vocabulary_state, verified_evidence, frozen_policy) -> { vocabulary_state, review_history }`. Dispatch by the recorded reducer version. Inputs include Level, Stage, counters and dates, assessment kind, outcome, assistance, new-context evidence, frozen local date and policy version. Outputs are the complete resulting vocabulary state, including the reducer-derived due date, and the review-history record with prior and resulting values. Commit both projections with the source/encounter lineage and the event, or reject the entire batch. Replay must invoke the same versioned reducer and compare both values. P03 rejects assessments and introductions requesting schedules. The client never supplies an authoritative due date.

Store corrections as future compensating events with an owned target and declared dependency handling. P03 reserves their v1 contracts and rejects execution. P07 owns legacy snapshots and import manifests. Operator export, privacy erasure and backup re-erasure have separate authorization and retention rules.

## References

- [P01 event contract](../p01/EVENT_CONTRACT.md) and [transaction design](../p01/TRANSACTION_DESIGN.md)
- [PostgreSQL transactions](https://www.postgresql.org/docs/current/tutorial-transactions.html), [row locking](https://www.postgresql.org/docs/current/explicit-locking.html), [isolation](https://www.postgresql.org/docs/current/transaction-iso.html), [constraints](https://www.postgresql.org/docs/current/ddl-constraints.html) and [deferred checks](https://www.postgresql.org/docs/current/sql-set-constraints.html)
- [PostgreSQL RLS](https://www.postgresql.org/docs/current/ddl-rowsecurity.html), [privileges](https://www.postgresql.org/docs/current/ddl-priv.html) and [function security](https://www.postgresql.org/docs/current/sql-createfunction.html)
- [PostgREST RPC](https://docs.postgrest.org/en/stable/references/api/functions.html), [PostgREST transactions](https://docs.postgrest.org/en/stable/references/transactions.html), [Supabase Data API security](https://supabase.com/docs/guides/api/securing-your-api) and [migration management](https://supabase.com/docs/guides/deployment/database-migrations)
- [Supabase Data API opt-in changelog](https://supabase.com/changelog/45329-breaking-change-tables-not-exposed-to-data-and-graphql-api-automatically), [PostgREST v14 upgrade](https://supabase.com/changelog/41288-data-api-upgrade-to-postgrest-v14) and [CLI v3 change](https://supabase.com/changelog/supabase-cli-v3)
