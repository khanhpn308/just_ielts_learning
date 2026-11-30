# Conflict and closure invariants

The owner profile lock serializes writes, consent changes, stop actions, activity fences and the evidence insert that could introduce required work. A stale revision, changed checkpoint or identity conflict leaves the committed prefix intact. Qualified manifest reconciliation takes the same lock, verifies that prefix and makes the old suffix ineligible; it does not resolve or erase session activities or fences. A subsequent plan requires a fresh native action, exact validation and confirmation. A replacement with a retired committed prefix links to that plan and rechecks its ordered receipts before execution. A pending P06.3 event whose bound revision is now stale retains its original ID and time and remains unresolved. The P06.3 proof format freezes the complete event, including that revision.

Only an authorized session-end plan can close. The last eligible chunk must end with the one exact `SESSION_CLOSED` identity. All preceding chunk receipts must verify in order. Every required observation must be accounted for, including actual captures and session-centric durable activity coordinated before presenting or accepting new learning work, regardless of whether a closure manifest already exists. If durable coordination is unavailable, new learning work fails closed before local acceptance. The exact current session checkpoint must match the expected predecessor checkpoint, and the final checkpoint must preserve the unfinished item and next action. Competing plans have distinct grant IDs and are serialized by the same lock; the losing revision cannot execute.

A committed opening or lexical prefix leaves the session active. A completed close requires a new exact read of the session, final checkpoint and ordered receipts. A closed session can still have an unfinished curriculum item. Historical P03 fixture owners keep their original isolated synthetic path. P06.4 enrollment continues to bar new historical submissions even when a caller presents an exact legacy fixture intent.

End-without-save records a qualified native decision, revokes earlier scoped grants and reconciles visible receipts without disposing of unresolved work. The actual checkpoint and any committed observations remain available. A repeated no-save action reads its disposition without revoking grants issued after the original stop.

[Approved lifecycle policy](../../p03-1/APPROVED_LEARNING_POLICY_V1.md#d14-session-lifecycle) · [Session-end contract](../../p03-1/SESSION_END_SAVE_CONTRACT.md)

## R3 final closure and reachability

Before writes, execution checks the verified prefix, live revisions, checkpoint, grant and activity eligibility. The final `SESSION_CLOSED` conditional independently verifies mode, terminal chunk, close identity, active/paused checkpoint and its exact payload, remaining evidence, activity and intake/fence conditions. The owner lock prevents ordinary activity intake between the two checks. M3 was masked in the tested activity-first scenario (CI #5). CI #6 verified the distinct final identity predicate under a privileged persisted-grant fault; baseline rejected it and the M3 mutant committed. The ordinary activity-first case remains masked. Historical bare-UUID reconciliation must not be promoted to a qualified disposition solely by migration; current backfill provenance requires targeted verification.

[R3 implementation, evidence, open findings and original A–G traceability](R3_SESSION_ACTIVITY_AND_RECONCILIATION_REPORT.md).


## Final release status (2026-11-30)

U1 is corrected by `20261130105056_p06_5_u1_legacy_provenance.sql` and verified on `2ec26f19f5297213c452b60c5e44f01cf763afe5` in CI #10. Ambiguous closed history requires maintenance review; valid historical records are not rewritten. Local/synthetic acceptance is complete within the exercised scope; hosted/production and independent audit remain outside it. See [current A–G decision](R3_SESSION_ACTIVITY_AND_RECONCILIATION_REPORT.md#current-ag-acceptance-localsynthetic-scope) and its final release evidence for scope, limitations and run references.
