# Durable submission architecture

The local learner channel uses P06.3 evidence and P06.4 confirmation to register an exact submission. P06.5 executes one registered chunk per transaction. The Tutor routing and MCP tool registry continue to offer preparation and retrieval. The private learner channel owns confirmation, execution, recovery and stop. The signed native session and the restricted save login identify the same provisioned learner before the database allows any operation.

| Layer | Data and authority |
| --- | --- |
| Learner channel | Captures actual actions and observes scope. GoTrue verifies the native bearer on each adapter call. |
| P06.3 | Stores immutable event and evidence documents with original observation times and digest pairs. |
| P06.4 | Stores the operation, action, confirmation, consent basis/version, native Auth context and exact `p06-4-manifest-v1` batch documents in the `p06-4-grant-v1` record. |
| P06.5 | Uses the grant UUID as the manifest ID. Stores the authenticated session selection, initial checkpoint, ordered committed progress, per-chunk receipt digest and checkpoint, and reconciliation disposition. Stores minimal pending observation and stop metadata, historical activity fences, session-centric activities and revisions, manifest activity bindings and qualified dispositions. |
| P03/P04 | Retain the canonical ledger, batch documents, receipt format, versioned projector and deterministic SRS reducer. |

Authorization and registration share a transaction. A chunk's ledger, required projections, owner revision, bridge proof and receipt progress also share a transaction. Network requests use separate transactions. The historical writer retains its P06.4 restrictive batch-insert policy. The dedicated NOLOGIN executor uses forced owner-scoped RLS and a separate insert policy. That role has no login, and the migration provisions no owner or native Auth access. The disposable lab adds narrowly scoped Auth grants and activates exact owner and installation combinations.

The local proof covers the approved P06.3 vocabulary scope and P03 synthetic opening, pausing and closing. Required practice, error, curriculum or other unsupported evidence remains pending. Production execution, hosted OAuth, public registration, corrections, migration of learner data and Tutor cutover stay disabled.

[Trusted evidence](../p06-3/TRUSTED_EVIDENCE_ARCHITECTURE.md) · [Save authorization](../p06-4/TRUSTED_SAVE_AUTHORIZATION_DESIGN.md) · [Supabase API privileges](https://supabase.com/docs/guides/api/securing-your-api) · [PostgreSQL row security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)

## R3 authority boundary

Coordinate durable activity before presenting or accepting learning work, even without a manifest. The owner/installation/session registry is authoritative across gateway restarts. `COORDINATED`, `PRESENTED`, `CAPTURE_PENDING`, `CAPTURE_UNCERTAIN`, `CAPTURED`, `VALIDATED`, `UNSUPPORTED`, `ACCOUNTED`, `QUALIFIED_DEFERRED`, and `REJECTED` distinguish pending, eligible, accounted and explicitly disposed work. The native ingress must not infer durable capture from a local response. `activity_revision` tracks state changes; `intake_revision` tracks new work. The authorization snapshot binds the activity revision and digest, and registration stores a separate binding including the intake revision. Reconciliation and stop use exact qualified learner decisions, not arbitrary UUIDs. Historical upgrade provenance is under review; see the open finding in the R3 report.

[R3 implementation, evidence, open findings and original A–G traceability](R3_SESSION_ACTIVITY_AND_RECONCILIATION_REPORT.md).


## Final release status (2026-11-30)

U1 is corrected by `20261130105056_p06_5_u1_legacy_provenance.sql` and verified on `2ec26f19f5297213c452b60c5e44f01cf763afe5` in CI #10. Ambiguous closed history requires maintenance review; valid historical records are not rewritten. Local/synthetic acceptance is complete within the exercised scope; hosted/production and independent audit remain outside it. See [current A–G decision](R3_SESSION_ACTIVITY_AND_RECONCILIATION_REPORT.md#current-ag-acceptance-localsynthetic-scope) and its final release evidence for scope, limitations and run references.
