# Transaction and idempotency contract

## Submit and recover

Send `POST /rpc/submit_learning_events` on the isolated Data API with `Content-Profile: ielts_p03_api`, `Content-Type: application/json`, a verified bearer token and the exact [P01 submit v1 request](../p01/schemas/v1/submit.schema.json). PostgreSQL accepts a single unnamed `json` parameter so it can detect duplicate members before conversion to JSONB. Enforce UTF-8, a 256 KiB raw body, 100 events, 16 JSON levels (the root is level 1) and 32 KiB per stored JSONB payload. Validate P01 v1 JSON Schemas at trusted approval time. Direct callers cannot widen that approval and receive bounded shape, semantic and privilege checks in PostgreSQL.

A successful [batch response](schemas/v1/batch-response.schema.json) contains the batch UUID, final committed revision, policy version and the ordered [v1 event receipts](../p01/schemas/v1/receipt.schema.json). A receipt has its event and batch UUIDs, committed revision, commit sequence, hex SHA-256 of PostgreSQL 17 UTF-8 payload JSONB text and the first ingress timestamp in UTC. With the same token scope, `get_event_receipt(requested_event_id)` returns the committed receipt with its policy version, or null for unknown and foreign receipts. P02's existing receipt shape stays compatible.

- `COMMITTED` confirms a new transaction. PostgREST returns success after PostgreSQL commits.
- `ALREADY_COMMITTED` returns the original metadata in original event order. The response and receipt status label change to reflect the retry.
- `CONFLICT` carries an explicit code and, when established, the current owner revision. Keep the original identifiers. Use the receipt lookup after an uncertain outcome. Resubmit the same request on a retryable transaction conflict. Obtain fresh intent after a stale revision or changed observation.
- `REJECTED` carries a bounded code and an applicable event position. No batch effects persist. HTTP authentication, permission and parsing failures may occur before an RPC status is returned.
- `PENDING` belongs to the client. Store and reconcile it privately. A timeout is an unknown outcome until receipt lookup or exact retry resolves it.

## Apply one transaction

1. Verify the local signed Auth claims and active password session. Check whether the owner can read receipts or submit. Validate the request representation and root shapes.
2. Acquire the owner profile row with `SELECT FOR UPDATE` at Read Committed. Apply a 750 ms lock budget and a 5 second lab REST statement budget. Recheck operation-specific permission under the lock.
3. Check the prior batch first. Compare the persisted ordered JSONB document and every stored event ID, position, payload JSONB and server payload hash. Preserve source metadata, observation time, frozen local fields, expected revision, session and lineage in the attested request. JSON object key order and insignificant whitespace carry no identity. Optional field presence is part of the request. A valid change that preserves JSONB numeric equality but changes the payload hash still conflicts.
4. For a new batch, reject event reuse. Require the exact, current, unexpired and unrevoked owner intent. Check the current initial revision and each consecutive expected revision. Resolve previously verified source rows locally. Validate each transition against the batch's already-applied events and projections.
5. Append all canonical events and apply every mandatory projection. Advance the profile once to the final revision. Force deferred constraints before forming the response. A caught failure rolls back the write subtransaction. An uncaught abort rolls back the REST transaction.

The row lock is scoped to one owner. Administrative fixture changes to an intent or permission use the same profile lock. Exact retries continue to work after intent expiry or revocation when the caller still has current receipt-read permission. A newer owner's profile revision does not change an older batch's returned revision.
