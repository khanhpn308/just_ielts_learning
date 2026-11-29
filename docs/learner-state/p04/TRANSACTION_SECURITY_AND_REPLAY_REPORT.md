# Transaction, security and replay

## Transaction boundary

The existing P03 RPC verifies the signed GoTrue token and live password session. It reads owner permissions, validates the request and locks that owner's profile. An exact committed retry needs current receipt-read permission. A fresh write needs current write permission, unexpired and unrevoked exact intent, and consecutive expected revisions. For P04, the projector validates evidence and computes the transition before the ledger append. It applies the state and history projections after the append. The transaction advances the owner revision and forces deferred constraints before preparing receipts. PostgREST commits the transaction before returning its result.

The P04 projector requires matching private evidence for the exact event. Bad evidence or a failing required projection cancels the entire batch. A later event in the batch can see projections from earlier events in that batch. Clients recover from a lost response using the existing receipt RPC or exact retry.

## Privilege review

- The one replaced `SECURITY DEFINER` function retains owner `ielts_p03_writer`, fixed `pg_catalog, pg_temp` search path, original explicit execute grants, and the locally exposed P03 API schema. The owner is `NOLOGIN NOINHERIT NOBYPASSRLS`.
- The ledger helper, reducer, dispatch, and projector use invoker permissions in the private P03 schema. Only the writer has their application execute grants. The migration temporarily grants schema CREATE and SET ROLE to replace the owned RPC, then withdraws them.
- The writer can select and insert SRS state/history, update only mutable vocabulary state columns, and read its own observation attestations. It cannot change policy IDs, edit history, alter the schema or assign operator proofs. The operator inserts attestations in a separate unexposed schema. Forced RLS and owner scope apply to all three relations.
- The P04 migration retains the disabled default. Local fixture setup grants the existing P03 API permissions after creating isolated users and synthetic configuration.
- An attestation supplies evidence for the exact event. Write authorization still requires the configured synthetic issuer, active owned session, operation permission and exact unexpired save intent. The disposable runner uses database operator credentials for fixture setup and clone checks. The learning RPC uses the learner's synthetic bearer credentials.

## Runtime security evidence

| Check | Observed result |
| --- | --- |
| Competing assessments | Both authenticated transactions waited on the same owner row. One advanced the stage and appended one review. The other returned `STALE_REVISION`. A different owner committed while the first owner's row was locked. |
| Authorized retry | Receipt lookup recovered a committed SRS assessment. The exact revoked-intent retry returned the original receipt metadata. Changed event contents and a second binding for the same trusted observation failed. |
| Atomicity | Introduction and assessment committed together at equal UTC instants. A valid first event followed by an invalid event rolled back. Injected projection and deferred constraint failures preserved prior state, history and revision. |
| Scope | Direct RPC denied absent, expired and revoked credentials, owner forgery, missing current write permission and missing exact intent. Foreign item and session references failed. Genuine re-encounter added a compatible source and preserved existing SRS state. |
| Direct database role | The authenticated role could not insert SRS state, review history or attestations and could not call the private reducer. The original P03 administrative and ledger denials passed again. |

## Clone verification

Use `supabase/p04/replay.sql` on the named disposable clone created by the runner. Validate the supported recorded policies, owner sequence, complete batch positions, homogeneous batch policy and canonical event reconstructed from its saved request. Rebuild by owner and commit sequence using the same dispatch and projectors as ingress. Clone replay reads immutable source and attestation records and uses frozen calendar data. It checks 16 relations, including both SRS projections. A count or hash mismatch aborts the clone transaction. Source DB and unsupported histories are refused.

The original P03 replay script and its evidence remain separately reproducible. P04 clone verification preserves the canonical event/ingress metadata and batch document from which P03 receipts are generated.

## Implementation run clone results

Both full clone runs committed and returned identical manifests. They covered all 13 fixture branches together with the original P03 history and the additional civil-time and authorization records. A corrupted SRS state, a missing review row, a draft event policy, an unknown legacy baseline and a missing canonical event were each refused. The clone retained its prior state on mismatch.

| Relation | Count | SHA-256 |
| --- | ---: | --- |
| `attempt_items` | 4 | `6bb9aa7c7069553baaf599e996203be51b24f97da5ee475af0e173a5a3d34f66` |
| `error_groups` | 1 | `a31c15ecf5ea0bd051633238b3c32a6957d2ac7331a5c9bb1ff61050af47bdaf` |
| `error_occurrences` | 2 | `35065e21adc011b33037cb017934e4ecc6972086e3ae055ec1e29060f39eeb2b` |
| `item_sources` | 27 | `921bbaf56a9f0eaebe8e4cf227f6fac06670d58967d68e06ea0578b74af9e63e` |
| `learner_profiles` | 2 | `45d0f2d5a8d97650efa714290945e1569cdca486f3fb274d24c52ba822d12290` |
| `learning_events` | 440 | `6a26c32712ada549843225dc1580ede5ea5f19bf012d450114ac7bfb7bfd6451` |
| `learning_items` | 24 | `51e362e080e8a31694ca1c7b7fb2457ec063d8253064c2c098be821a9ad15f2a` |
| `practice_attempts` | 2 | `b4ed01d7a464205166ee942af909bee5814ceaeb29391ec66d379762d559bcae` |
| `review_history` | 78 | `df83a72e302020ebde998bba80cf8a569b732f5bf31e617e08d951a95ab54979` |
| `source_refs` | 3 | `c31b5eaa57826265315e8cc64a399bd45ecb186d831a192d1d4f2c41fd1ece96` |
| `study_sessions` | 21 | `d6dd70070fc481e91f628393b211f9636ac1919c00414de5286c04cd761e0969` |
| `submission_batches` | 157 | `cbe48360cf6a2d98b5b732109dcea631789e7847c94b3d43d84d0310122824e3` |
| `topic_progress` | 1 | `d903d9ce1aca3a8e4dcb109bdf8083b0e97fca54a5a7ee73d2df553cbbce5f98` |
| `track_state` | 3 | `ea10e0775df939019c9994f45f45e03b5a4bfd51f35f8c248bddf4f6460608c4` |
| `unit_progress` | 1 | `ae4299861210b19f7cdf4886b369a52acb174d4be2aee0693452f6f40afb5262` |
| `vocabulary_state` | 18 | `f891e264423f6ce394c0f1a5d78fe9eec14fb9d1347ac9e0b796623b9862cc9d` |

## Fresh checkpoint clone results

Both clone transactions in the November 29, 2026 checkpoint run committed with identical 16-relation manifests. The same run refused the learner-facing database, a modified schedule, a missing review row, an unsupported policy, an unknown baseline and a canonical sequence gap. Independent installations generate new synthetic UUIDs and receipt times, so compare row hashes between clone runs on the same installation.

| Relation | Count | SHA-256 |
| --- | ---: | --- |
| `attempt_items` | 4 | `9dbf1b94b27be1488a9054dd8bc016ae2ec486f838ba6001f0344d0314bdecf4` |
| `error_groups` | 1 | `95311f38f912459951966cb9fdc20ff6599f503538b009a23632d851399c88b8` |
| `error_occurrences` | 2 | `40ed86b1690432a3c910ea80a75e26b4cbf68c3c07d675270fc2c1fc82702c03` |
| `item_sources` | 27 | `c478b7abc5de9c917f886955efb38fa67a5fa4d4ca350d69fba31c92f4cc3d91` |
| `learner_profiles` | 2 | `1b1737fe0f02e4ed93f10c07ff6bb964d2cadbd0128b904afa09b1ab9e3cdb00` |
| `learning_events` | 440 | `1eb60750f497e357a6aa3a4928650f322a5c222d2494cd2f1aa3a8de27b2ce43` |
| `learning_items` | 24 | `4f735c71cd66ba0263563a004cf9068b7a25b1c795f909d046c4444e348658e2` |
| `practice_attempts` | 2 | `4539d05e3ff048507f14dad7f3ff5a35acb58ddac5d104e996ab0d4904c4566b` |
| `review_history` | 78 | `8c6cc64001280eb4301e096e0c1be0983bac6e5d2158d8849ac58bcf95776486` |
| `source_refs` | 3 | `d8321177ed4f7509e53e071c1bf6a0470f6e53e392c15e80c1a4e7dbef19643e` |
| `study_sessions` | 21 | `5452e7e3d9d9613745e39f0ec93b704a495baa2008ed0321308bf31db1e9ac26` |
| `submission_batches` | 157 | `7875ee9b455ff1ff3eed9cbaf98a03f3db51c4bfa71aa32e88342fc39afc3fb9` |
| `topic_progress` | 1 | `53062fcce133db98173cbc60b411af22713bd4f8ca1917707f8093a18c645ebd` |
| `track_state` | 3 | `9f461152bddd2c6c4b66061a23c3acb3235e5bd51724b96b794d4792786acc5f` |
| `unit_progress` | 1 | `a03ab2fc63b77da089a73db204135a8153c086dbad5ebd4398465d2ce75c1066` |
| `vocabulary_state` | 18 | `ff74fd6b81e3490d3a2ffdd1c5859cd46efc3574a34de6b00d9c57c5d77306b2` |

[PostgreSQL row security](https://www.postgresql.org/docs/17/ddl-rowsecurity.html) · [PostgreSQL definer security](https://www.postgresql.org/docs/17/sql-createfunction.html) · [Deferred constraints](https://www.postgresql.org/docs/17/sql-set-constraints.html) · [PostgreSQL explicit locking](https://www.postgresql.org/docs/17/explicit-locking.html) · [Supabase API grants](https://supabase.com/docs/guides/api/securing-your-api)
