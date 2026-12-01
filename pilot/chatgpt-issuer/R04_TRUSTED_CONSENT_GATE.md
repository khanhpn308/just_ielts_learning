# R04.7C.9 — independent consent release gate (design, not activation)

## Current boundary

The hosted pilot uses one synthetic owner, one installation and one learning session. P064 and P065 must both deny any other tuple before any activity, grant, or ledger mutation. The candidate is deliberately snapshot-only. P065 snapshot can create internal session metadata when the owner is enabled; it is not a general read-only function. The existing durable owner allowlist remains empty on Cloud. No direct P03 writer, settings login, MCP write tool or standing consent.

The private terminal already renders and checks an exact digest; however, Save Runtime can construct its own confirmation JSON. A correct digest is integrity evidence, not proof that the human independently approved. The synthetic MCP UI is also not proof of human authorization.

## Required next implementation

Use an independently authenticated approval channel controlled by the learner/operator, not by the Save Runtime or model. For this one synthetic pilot the operator can review the complete manifest in a private trusted channel; do not claim the channel is production-ready until its authentication and server proof are qualified. The approval authority must bind the owner, installation, learning session, authenticated session, action, exact manifest digest, expected revision and expiry. A single-use approval must be consumed atomically with grant issuance/registration, with the existing exact-document and durable idempotency checks retained. Runtime must not create, extend or change approval records. An exact retry may recover its existing receipt but cannot authorize a different manifest. Denial, timeout, logout, wrong owner/session, stale revision, malformed digest, substituted body, replay and missing approval must fail closed. Separate review of the persistence schema, ownership, RLS, and ACL is required before deployment. No automatic save in this pilot.

## Acceptance sequence

1. Candidate guard CI: both server functions reject wrong session/install/client, missing session, direct issue, authorize/register/execute/reconcile and activity writes; positive snapshot and legacy regression still work.
2. Controlled hosted guard deployment with exact function fingerprints and metadata preservation. No writer activation at this step.
3. Independent approval authority implementation and negative tests including forged confirmation from Save Runtime without matching approval. Verify no durable grant on rejection.
4. Only after these gates pass, enroll the one exact pilot in P065 and use the existing first_save reference for one SESSION_OPENED and one ITEM_INTRODUCED. Verify precommit revision zero, explicit approved manifest, postcommit revision two, exact P05 receipts/session/item; unknown outcomes require reconciliation.
5. Qualify actual user-facing UI integration and separate installation portability later. No real learner writes or main merge on the basis of the local tests.

This is a bounded pilot design, not a general session-routing architecture. The fixed IDs are not reusable for another learner. Do not weaken the snapshot-only guard or add lab_owners to the hosted database until the replacement consent gate is implemented and independently qualified.

## R04.7C.10 candidate implementation
A private forced-RLS operator-owned approval table stores the exact full scope and authorize body, confirmation/grant identifiers, approved revision, bounded expiry and consumed transaction ID. Operator is the independent trusted principal for this synthetic-only qualification; a product user channel is not yet implemented. Internal P065 claim helper atomically sets consumed_xid once, and P064 claimed helper verifies the exact nested request in the same transaction. Neither runtime group may insert/read/update approvals or invoke the helpers directly. Existing P065 owner/auth/revision lock and P064 canonical validation remain required. The integrated candidate intentionally leaves the snapshot-only guard intact. Disposable CI qualifies exact binding, missing/expired/stale/substituted approvals, same-transaction proof, rollback and one-time use; the fixture is not a complete valid learning manifest and this does not qualify a positive end-to-end writer transaction. Do not deploy this candidate to Cloud. Separate release of the guard, independent operator review mechanism, and actual manifest/grant/receipt tests remain required.

## R04.7C.11 end-to-end candidate
R04.7C.10 CI passed 130 checks (40 units, 90 runtime markers). Add independent operator review primitive: canonical full scope and authorize body, exact manifest digest and derived grant ID, full request digest and explicit second approval. The storage callback belongs exclusively to a separately authenticated operator; the module itself does not provide authentication or a hosted operator credential. Disposable integration fixture tests actual valid first-save manifest, denial with no approval, decline, direct P064 issue denial, tamper, forced registration failure rollback, exact authorization retry and authenticated P05 receipt verification. Only the disposable lab releases the snapshot-only guard; no Cloud writer release. Existing local lifecycle tests remain separate. CI pending; do not deploy the lab SQL on Cloud.
