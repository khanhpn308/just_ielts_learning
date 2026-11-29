# Synthetic write pilot design

**DESIGNED_ONLY.** Start implementation only after real reads in the intended Project and explicit owner approval for the synthetic write. Execution also requires explicit authorization. This proposal is separate from the Progress Engine.

Use a dedicated isolated synthetic schema with a single table keyed by `(learner_id, request_id)`. Store a bounded enum value such as `probe_a` or `probe_b`, committed timestamp, and immutable receipt fields. There is no user-provided owner ID, free-form content, update, delete, ledger write, or projection mutation. Use forced RLS, grant only narrow operation-specific access to a non-login non-bypassing role, and expose only dedicated write/receipt RPCs. Bind the row to `auth.uid()` or the reviewed equivalent verified identity. Use a separate write scope and accurate tool annotations with `readOnlyHint: false`, `destructiveHint: false`, `idempotentHint: true`, and `openWorldHint: false`. Let ChatGPT ask for confirmation normally.

Accept a canonical UUID and the bounded enum. In a transaction, insert under the unique owner/request key. A racing duplicate waits for the winner or receives a retryable error. An identical retry reads the existing stored receipt. A changed value with the same request ID returns a conflict. The receipt contains the original request ID, enum and committed timestamp and remains stable across retries. A separate owner-scoped read returns null for unknown and other-owner results. Comparison, insert and receipt lookup must stay isolated from the authoritative learner schema.

| Planned test | Expected result |
| --- | --- |
| Authorized write and immediate receipt read | One synthetic row and one stable receipt. |
| Fresh ChatGPT Project conversation and Codex | Each authorized client reads the same receipt under the same synthetic owner. |
| Exact duplicate and concurrent duplicate | One row and the original receipt. |
| Same ID with changed value | Conflict and original receipt preserved. |
| Other owner, malformed input, missing scope, revoked token | Other owner reads null and cannot change the first owner's row. Other negative requests fail closed. |
| Admin, update, delete, direct SQL and existing learner data | No such operation exposed. Compare existing event and projection counts/digests before and after. |

No synthetic write implementation, migration, cross-client write, or receipt read-back is present in this package. Owner authorization is required before execution.
