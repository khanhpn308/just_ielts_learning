# P03 requirements and acceptance traceability

| Gate | P00 requirements and P01 contract | Local evidence and remaining work |
| --- | --- | --- |
| AC-01 | FR-01/08/10 and P01 sessions/track checkpoint | PARTIAL. Exact checkpoint, explicit candidates, independent topic and evidence-backed unit. Cross-device learner updates and D14 policy remain open. |
| AC-02 | FR-02/03/04 and item identity/source/encounter | PARTIAL. One first introduction and a distinct repeat/session/source are preserved in the synthetic scope. D05 and P05 read APIs remain open. |
| AC-03 | FR-05/06 and v1 assessment semantics | DEFERRED. P04 must settle D03/D04 and validate the reducer and schedules. |
| AC-04 | FR-07/12 and observation/retest | POLICY_BLOCKED. Fixture verifies occurrence history and open groups. D08 blocks authoritative classification, retest and closure. |
| AC-05 | FR-09/12 and attempt evidence | PARTIAL. Exact fixture scope distinguishes unseen/repeat, and no provisional evidence enters verified scores. D12 governs cross-ref scope and authoritative grading. |
| AC-06 | NFR-02 and P01 exact batch/sequence design | VERIFIED_LOCAL. Atomic commits, receipt lookup after lost response, exact retry, identity conflicts and genuine row lock tests. |
| AC-07 | NFR-02/08 and P01 versioned replay | PARTIAL. Rollback and replay apply to all P03 projections in a clone. P04/P07 own scheduled data and baseline import. |
| AC-08 | NFR-01/09 and owner-scoped SQL/RPC | VERIFIED_LOCAL. JWT/session checks, P03 REST and SQL denial, read scope and forced RLS. Hosted behavior is a separate gate. |
| AC-09 | FR-15 and consent metadata | POLICY_BLOCKED. Only exact synthetic intents may authorize writes. D06 blocks actual writes. |
| AC-10 | NFR-07/10 and frozen event civil time | PARTIAL. Local and UTC midnight boundaries, wrong times, old actions and receipt recovery tested in the lab. P06 owns persistent pending and multi-device reconciliation. |
| AC-11 | FR-11/16 and NFR-03/04 | NOT_TESTED. P03 runs a small transaction timing case. P05/P08 own retrieval scale and end-to-end acceptance. |
| AC-12/14 | FR-13/14 and NFR-01/06 | DEFERRED. Preserve P07 import/privacy and separate correction approvals. |
| AC-13 | NFR-05/09 | PARTIAL. Scoped leak checks and ephemeral teardown. Quota, capacity and backup policy remain open. |
| AC-15 | FR-01/16, MCP and receipt contract | HOSTED_BLOCKED. Historical demo and current local Codex reads remain valid. Actual cross-client write/read and receipt proof are outstanding. |
| AC-16 | NFR-11/12 installation isolation | PARTIAL. P02.1B two-installation regression and independent GoTrue token denial in the P03 lab. Hosted grants and resource binding remain open. |
| AC-17 | FR-17/18 authoritative cross-client state | HOSTED_BLOCKED. Local REST proves a single PostgreSQL authority. Real client write/read and fresh-conversation checks remain open. |
| AC-18 | NFR-13 hosted availability | HOSTED_BLOCKED. No hosted OAuth, distributed state or learner writes were tested in P03. |
| AC-19 | NFR-14 portability and recovery | PARTIAL. Pinned local stack plus a verified clone replay. Upgrade, key rotation and backup restore across independent installations remain release evidence. |

P00 source, ownership, evidence, consent and no-leakage rules remain in force. [Decision checkpoint](POLICY_DECISION_CHECKPOINT.md) · [Projection matrix](EVENT_PROJECTION_MATRIX.md) · [P01 transaction design](../p01/TRANSACTION_DESIGN.md) · [P00 acceptance criteria](../ACCEPTANCE_CRITERIA.md)
