# Receipt and recovery protocol

Three hashes have distinct inputs.

| Contract | SHA-256 input |
| --- | --- |
| P06.3 | UTF-8 PostgreSQL JSONB text of the exact event or complete private attestation document. |
| P06.4 | Compact UTF-8 JSON of the manifest, chunk document or event array, with sorted keys and original array order. |
| P01 | UTF-8 PostgreSQL JSONB text of the event payload only. |

The PostgreSQL verifier reconstructs the canonical event from the stored position and request. It checks the exact batch document, event identity, position, committed revision, commit sequence, policy, original receipt timestamp and payload hash. It checks the stored progress hash of the ordered receipt list on read-back. The client makes a separate read after a successful write response and compares the receipts before sending the next chunk. An HTTP or SQL response without authoritative read-back leaves the outcome pending.

On timeout, loss of response or restart, use the exact session, manifest ID and digest. An exact event lookup can return a canonical receipt. An exact committed chunk retry returns the original fields, even when the grant has expired or been revoked, if the current caller still has read authority. A missing receipt leaves the outcome uncertain. Resume based on database progress. If the next chunk remains eligible, reuse its stored exact identity and digest. The gateway never manufactures a replacement event on timeout.

Restore source references, canonical batch documents and ledger, both private evidence formats, policy/reducer versions, owner and installation scope, grant and consent provenance, manifest registration and progress, pending observation metadata, activity fences and stop records together. The clone runner verifies private record hashes and reconstructs 16 canonical relations in commit sequence. The operational records cannot be recreated from learning projections alone. The restored Auth and installation state need review before writes can resume.

P07 owns tested coordinated backups, a recovery window, capacity planning and privacy retention. Preserve operational history while pending, under reconciliation or needed for receipt verification and replay. The lab uses a disposable local store. There is no retention deletion job.

[P03 replay and recovery](../../p03/REPLAY_AND_RECOVERY_REPORT.md) · [PostgreSQL backup and restore](https://www.postgresql.org/docs/current/backup.html)
