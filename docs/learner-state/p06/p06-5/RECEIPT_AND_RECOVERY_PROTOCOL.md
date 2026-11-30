# Receipt and recovery protocol

Three hashes have distinct inputs.

| Contract | SHA-256 input |
| --- | --- |
| P06.3 | UTF-8 PostgreSQL JSONB text of the exact event or complete private attestation document. |
| P06.4 | Compact UTF-8 JSON of the manifest, chunk document or event array, with sorted keys and original array order. |
| P01 | UTF-8 PostgreSQL JSONB text of the event payload only. |

The PostgreSQL verifier reconstructs the canonical event from the stored position and request. It checks the exact batch document, event identity, position, committed revision, commit sequence, policy, original receipt timestamp and payload hash. It checks the stored progress hash of the ordered receipt list on read-back. The client makes a separate read after a successful write response and compares the receipts before sending the next chunk. An HTTP or SQL response without authoritative read-back leaves the outcome pending.

On timeout, loss of response or restart, use the exact session, manifest ID and digest. An exact event lookup can return a canonical receipt. An exact committed chunk retry returns the original fields, even when the grant has expired or been revoked, if the current caller still has read authority. A missing receipt leaves the outcome uncertain. Resume based on database progress. If the next chunk remains eligible, reuse its stored exact identity and digest. The gateway never manufactures a replacement event on timeout.

Restore source references, canonical batch documents and ledger, both private evidence formats, policy/reducer versions, owner and installation scope, grant and consent provenance, manifest registration and progress, pending observation metadata, historical activity fences, session states/revisions, session activities, manifest activity bindings, qualified activity dispositions and stop records together. The clone runner verifies private record hashes and reconstructs 16 canonical relations in commit sequence. The operational records cannot be recreated from learning projections alone. The restored Auth and installation state need review before writes can resume.

P07 owns tested coordinated backups, a recovery window, capacity planning and privacy retention. Preserve operational history while pending, under reconciliation or needed for receipt verification and replay. The lab uses a disposable local store. There is no retention deletion job.

[P03 replay and recovery](../../p03/REPLAY_AND_RECOVERY_REPORT.md) · [PostgreSQL backup and restore](https://www.postgresql.org/docs/current/backup.html)

## R3 recovery

Persist the registry independently of plans. A failed or uncertain capture remains pending until authoritative read-back or an exact qualified disposition. Retry and continue preserve pending activity; recover verifies a committed observation; deferral preserves the original record and cannot discard validated savable evidence. A retired plan does not erase pending work. The operational manifest enumerates all tables in the private schemas, including the new R3 tables; replay checks disposition provenance and rejects closed sessions with unresolved activity. Historical R2 reconciliation provenance on upgrade is an open review item. P07 must verify full-fidelity restoration, not just canonical projection rebuild.

[R3 implementation, evidence, open findings and original A–G traceability](R3_SESSION_ACTIVITY_AND_RECONCILIATION_REPORT.md).


## Final release status (2026-11-30)

U1 is corrected by `20261130105056_p06_5_u1_legacy_provenance.sql` and verified on `2ec26f19f5297213c452b60c5e44f01cf763afe5` in CI #10. Ambiguous closed history requires maintenance review; valid historical records are not rewritten. Local/synthetic acceptance is complete within the exercised scope; hosted/production and independent audit remain outside it. See [current A–G decision](R3_SESSION_ACTIVITY_AND_RECONCILIATION_REPORT.md#current-ag-acceptance-localsynthetic-scope) and its final release evidence for scope, limitations and run references.
