# Selective retrieval design

P05 reads P03 and P04 projections through one versioned RPC in the isolated PostgREST schema. A private, non-login PostgreSQL role has column-scoped SELECT and owner-scoped forced RLS. The P05 PostgREST listener exposes only the retrieval schema. A separate loopback listener runs the historical P02/P03 regression contracts. PostgREST authenticates the local token. The database checks the same live password-session, issuer, audience and expiry rules used by P03. An installation record and one explicit learner-and-operation permit are required. The receipt branch also checks the existing P03 receipt grant and uses its receipt function. Read permission is independent of save consent.

The STABLE RPC reads authorization, the profile revision, filters, counts, and the page from the calling statement snapshot. Each SQL template is fixed in the migration and values are bound parameters. PostgreSQL uses existing P01/P03/P04 projections and indexes. P05 adds no learning event type, cache, or projection. Install the additive migration before enabling the disposable lab with its separate Auth and REST grants.

## Query boundaries

- Read current scheduled vocabulary under `learning-policy-v1`. Return actual next dates and deliberate date filters. Preserve P03 lexical identity and unresolved physical state for exact item lookups.
- Use the exact session UUID for recaps. First membership, re-encounter events, actual assessment events and source links have separate query modes. Candidate sessions are presented in stable order for the caller to resolve. A checkpoint is read-only.
- Base forgetting reports on failure rows. Keep repeated failed attempts and unique failed days separate. Use existing error-group identity and two actual occurrences under the selected filters for recurrence.
- Return source, event and attempt references to identify authorized evidence. Exclude raw ledger payloads, private attestations, answer and correction slots, response excerpts, passages, transcripts, and answer keys. Store and retrieve no new corpus content.
- Treat expression names and learner-authored checkpoint, remedy and cause text as untrusted data. Assessment targets are internal metadata. P06 must control when a learner sees a target, solution or feedback, including partial submissions. P05 returns no assessment prompt or answer key, and tool output cannot authorize an action.
- Read curriculum evidence and practice status as stored. P03 source equivalence and completion proof remain synthetic. The active Tutor, P02 tools and P04 write/replay policy keep their existing contracts.

See the [wire contract](RETRIEVAL_API_CONTRACT.md), [pagination contract](PAGINATION_AND_SNAPSHOT_CONTRACT.md) and [analytics definitions](LEARNING_ANALYTICS_DEFINITIONS.md).
