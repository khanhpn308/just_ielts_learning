# Evidence identity and deduplication

The native action UUID identifies one observed action in the authenticated installation and owner scope. The gateway creates the exercise UUID at entry, gives the trusted learner channel the prompt and safe identifier, and checks it again on receipt. The event UUID is UUIDv5 of the observation UUID and the versioned name `p06-3:bound-event:v1`. The proposal must match that UUID and the frozen observation, source and session. The authenticated terminal may repeat an action UUID only with the same request.

| Case | Disposition |
| --- | --- |
| Exact learner-channel network retry | Return the original capture and timestamp. It cannot replace the latest learner turn or reenter an exercise. An obsolete teaching presentation or prompt cannot replay after its active context ends. |
| Repeated submission of the exact validated event | Private uniqueness and exact stored record equality return the original reference and issuance time. |
| Same observation with a changed event, source, flags, expected revision or another event ID | Reject a scope mismatch or return `OBSERVATION_ALREADY_BOUND` for reconciliation. |
| A second representation of the same exercise submission | Gateway permits one submission per exercise. SQL independently allows one evidenced binding per owner and exercise. |
| Genuine new independent assessment or repeated same-day failure | New learner action and new exercise instance. Each distinct observation gets its own event ID and frozen timestamp. P04 review counting remains a later reducer concern. |
| Ambiguous semantic duplicate without verified native identity | Retain as unresolved outside the authority. Similar text, shared day, or another client-supplied ID is insufficient to collapse or authenticate it. |

Private uniqueness covers observation, exercise and event IDs within the installation/owner tuple. Concurrent exact retries read the single committed row. Evidence rows are append-only for runtime roles. First-introduction proofs also enforce one row per lexical key in the owner scope. The adapter keeps an ephemeral keyed request digest for retry comparisons, which avoids keeping past raw messages for that purpose. It keeps pending submitted text in the bounded interaction. Loss of an unissued capture through restart requires reconciliation. A previously issued reference can be resolved privately if the exact event ID and authorized scope are available.

## Replay and retention

Historical replay still uses canonical event documents, ordered original batch requests, source references, original P04 private evidence, policy versions and frozen time fields. P06.3 adds no canonical events, projection state or reducer branch. A later approved replay path that consumes P06.3 evidence must retain its exact evidence/event pair and digests, the owner/source and lexical lineage references, frozen time fields, issuance provenance, policy and the immutable catalog/validator version. It must verify the event against its saved authorized batch and receipt and use commit sequence for reduction. Proof references cannot replace the original event or allowed batch authorization.

A validated row retains no full conversation, raw answers, credentials or answer-body digests. This limits later independent semantic rechecks to the recorded scope and original verifier. P07 owns capacity measurement, authorized retention, coordinated backup/restore, export and privacy handling. Preserve historical evidence and avoid destructive optimization. [P04 replay report](../../p04/TRANSACTION_SECURITY_AND_REPLAY_REPORT.md) · [P05 replay and scale evidence](../../p05/P05_IMPLEMENTATION_REPORT.md)
