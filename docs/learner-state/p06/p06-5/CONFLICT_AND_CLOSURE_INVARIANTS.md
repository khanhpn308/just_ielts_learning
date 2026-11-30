# Conflict and closure invariants

The owner profile lock serializes writes, consent changes, stop actions and the evidence insert that could introduce required work. A stale revision, changed checkpoint or identity conflict leaves the committed prefix intact. Explicit reconciliation takes the same lock, verifies that prefix and makes the old suffix ineligible. A subsequent plan requires a fresh native action, exact validation and confirmation. A replacement with a retired committed prefix links to that plan and rechecks its ordered receipts before execution. A pending P06.3 event whose bound revision is now stale retains its original ID and time and remains unresolved. The P06.3 proof format freezes the complete event, including that revision.

Only an authorized session-end plan can close. The last eligible chunk must end with the one exact `SESSION_CLOSED` identity. All preceding chunk receipts must verify in order. Every required observation must be accounted for, including actual captures observed after planning. The exact current session checkpoint must match the expected predecessor checkpoint, and the final checkpoint must preserve the unfinished item and next action. Competing plans have distinct grant IDs and are serialized by the same lock; the losing revision cannot execute.

A committed opening or lexical prefix leaves the session active. A completed close requires a new exact read of the session, final checkpoint and ordered receipts. A closed session can still have an unfinished curriculum item. Historical P03 fixture owners keep their original isolated synthetic path. P06.4 enrollment continues to bar new historical submissions even when a caller presents an exact legacy fixture intent.

End-without-save records a stable native action, revokes earlier scoped grants and reconciles visible receipts. The actual checkpoint and any committed observations remain available. A repeated no-save action reads its disposition without revoking grants issued after the original stop.

[Approved lifecycle policy](../../p03-1/APPROVED_LEARNING_POLICY_V1.md#d14-session-lifecycle) · [Session-end contract](../../p03-1/SESSION_END_SAVE_CONTRACT.md)
