# Manifest execution contract

P06.5 uses the existing [manifest and grant versions](../p06-4/schemas/v1/authorization.schema.json). The stored grant binds owner, installation, resource, client, issuing Auth session, exact study session, initial revisions, operation and consent. The manifest retains the original ordered documents, dependencies, evidence references and single final close identity. The progress table references both that grant and the committed batch. It has a unique record for each manifest position and for each owner and canonical batch.

| Private operation | Effect |
| --- | --- |
| `activity` | Establishes a durable fence on any outstanding `session_end` manifest before presenting or accepting new learning activity under the owner lock, and denies new learning activity once the session is closed. |
| `observe` | Retains the action UUID, kind and original observed time for potentially required work in the exact study session. Repeating the same observation metadata is idempotent. |
| `snapshot` | Verifies the private preparation snapshot against durable unsupported work. |
| `authorize` | Issues and registers the exact confirmed grant in one transaction. The trusted adapter uses the existing grant UUID derivation. |
| `register` | Validates a previously issued exact grant and stores its current initial checkpoint. |
| `execute` | Accepts the registered manifest reference, chunk number and expected chunk digest. Loads the exact document from storage and verifies current eligibility. |
| `read`, `receipt`, `list` | Recover the verified prefix, look up an exact event, or locate registered manifests for a selected session. |
| `reconcile`, `stop` | Revoke the outstanding suffix or stop all earlier grants for the selected session under the owner lock. |

Creation uses P06.4 validation and checks stable UUIDv5 batch and lifecycle identities, current source references, P01 wire shape, and required observations and checkpoint completeness. Each batch contains one registered policy, at most 100 events and at most 256 KiB of compact UTF-8 JSON. JSON depth is limited to 16 and a JSONB payload to 32 KiB. The lab keeps the 128 attested observation and 130 event bounds. Pending unsupported observations block authoritative closure. The native gateway keeps full messages and answers outside the durable manifest and progress tables.

Fresh execution locks the owner profile at Read Committed. It checks the live Auth session, installation, consent version, revocation, grant expiration, exact chunk, current revision and saved predecessor checkpoint. Predecessor receipt verification uses the committed batch and original document. P06.4's initial owner revision governs registration. For subsequent chunks the first event's `expected_revision` governs execution. The chunk writes the canonical batch and events, projects the learning state, verifies receipts, records progress and forces deferred constraints before returning.

The P06.3 bridge validates the exact immutable proof and copies its qualified fields to the P04 projector's existing proof shape within the chunk transaction. P04 continues to check prior introduction, source linkage, chronological eligibility and review history. Lifecycle events use the unchanged synthetic projector. The bridge and replay check use the original licensing and scope assumptions of the disposable lab.

[Mixed-policy plan](../p06-4/MIXED_POLICY_SUBMISSION_MANIFEST.md) · [P04 reducer](../../p04/SRS_REDUCER_DESIGN.md) · [Transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html) · [Deferred constraints](https://www.postgresql.org/docs/current/sql-set-constraints.html)
