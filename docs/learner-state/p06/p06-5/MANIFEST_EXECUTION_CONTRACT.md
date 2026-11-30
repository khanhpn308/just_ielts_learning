# Manifest execution contract

P06.5 uses the existing [manifest and grant versions](../p06-4/schemas/v1/authorization.schema.json). The stored grant binds owner, installation, resource, client, issuing Auth session, exact study session, initial revisions, operation and consent. The manifest retains the original ordered documents, dependencies, evidence references and single final close identity. The progress table references both that grant and the committed batch. It has a unique record for each manifest position and for each owner and canonical batch.

| Private operation | Effect |
| --- | --- |
| `activity` | Coordinates a durable session activity independently of manifests before presentation or intake, also recording compatible manifest fences when applicable. Denies activity after closure. |
| `observe` | Retains the action UUID, kind and original observed time for potentially required work in the exact study session. Repeating the same observation metadata is idempotent. |
| `snapshot` | Checks unresolved evidence and open activity; returns revision, intake revision and activity digest for exact preparation. |
| `authorize` | Issues and registers the exact confirmed grant in one transaction, rejecting stale activity snapshot bindings. The trusted adapter uses the existing grant UUID derivation. |
| `register` | Validates a previously issued exact grant, rejects unresolved activity and binds initial checkpoint, activity revision, intake revision and digest. |
| `execute` | Accepts the registered manifest reference, chunk number and expected chunk digest. Loads the exact document from storage and verifies current eligibility. |
| `read`, `receipt`, `list` | Recover the verified prefix, look up an exact event, or locate registered manifests for a selected session. |
| `reconcile`, `stop` | Require a qualified decision; retire the outstanding suffix or stop earlier grants without implicitly resolving activity. |
| `present_activity`, `reject_activity`, `leave_activity`, `uncertain` | Apply lifecycle-specific transitions with exact activity identity; leaving an exercise does not erase a pending capture. |
| `reconcile_activity` | Verify exact learner decision and activity/observation IDs, then recover, retry, continue or explicitly defer eligible non-savable work. |

Creation uses P06.4 validation and checks stable UUIDv5 batch and lifecycle identities, current source references, P01 wire shape, and required observations and checkpoint completeness. Each batch contains one registered policy, at most 100 events and at most 256 KiB of compact UTF-8 JSON. JSON depth is limited to 16 and a JSONB payload to 32 KiB. The lab keeps the 128 attested observation and 130 event bounds. Pending unsupported observations block authoritative closure. The native gateway keeps full messages and answers outside the durable manifest and progress tables.

Fresh execution locks the owner profile at Read Committed. It checks the live Auth session, installation, consent version, revocation, grant expiration, exact chunk, current revision and saved predecessor checkpoint. Predecessor receipt verification uses the committed batch and original document. P06.4's initial owner revision governs registration. For subsequent chunks the first event's `expected_revision` governs execution. The chunk writes the canonical batch and events, projects the learning state, verifies receipts, records progress and forces deferred constraints before returning.

The P06.3 bridge validates the exact immutable proof and copies its qualified fields to the P04 projector's existing proof shape within the chunk transaction. P04 continues to check prior introduction, source linkage, chronological eligibility and review history. Lifecycle events use the unchanged synthetic projector. The bridge and replay check use the original licensing and scope assumptions of the disposable lab.

[Mixed-policy plan](../p06-4/MIXED_POLICY_SUBMISSION_MANIFEST.md) · [P04 reducer](../../p04/SRS_REDUCER_DESIGN.md) · [Transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html) · [Deferred constraints](https://www.postgresql.org/docs/current/sql-set-constraints.html)

## R3 execution invariant

Owner serialization covers activity intake, attestation, authorization, disposition, and chunk execution. Final closure verifies the exact last event and current checkpoint, unresolved evidence, open activities, intake binding, and unresolved fences. Retiring a manifest is not a disposition of session activity. No adapter may replace this path with direct model-controlled writes.

[R3 implementation, evidence, open findings and original A–G traceability](R3_SESSION_ACTIVITY_AND_RECONCILIATION_REPORT.md).


## Final release status (2026-11-30)

U1 is corrected by `20261130105056_p06_5_u1_legacy_provenance.sql` and verified on `2ec26f19f5297213c452b60c5e44f01cf763afe5` in CI #10. Ambiguous closed history requires maintenance review; valid historical records are not rewritten. Local/synthetic acceptance is complete within the exercised scope; hosted/production and independent audit remain outside it. See [current A–G decision](R3_SESSION_ACTIVITY_AND_RECONCILIATION_REPORT.md#current-ag-acceptance-localsynthetic-scope) and its final release evidence for scope, limitations and run references.
