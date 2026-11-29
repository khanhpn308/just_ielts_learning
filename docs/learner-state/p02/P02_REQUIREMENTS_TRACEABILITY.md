# P02 requirements traceability

| Source | P02 evidence | State |
| --- | --- | --- |
| [NFR-01 and P00 security](../REQUIREMENTS.md) | Two verified Auth subjects, forced RLS, distinct operator and reader roles, private tables, a two-function allowlist and bounded read responses. See the [RLS validation](RLS_VALIDATION_REPORT.md) and [security test report](SECURITY_TEST_REPORT.md). | Implemented for the isolated synthetic read path. Future operations require their own authorization and runtime checks. |
| [NFR-09](../REQUIREMENTS.md) | Unlinked local stack, versioned config and migrations, ignored synthetic credentials, private test output. Production connection and hosted deployment omitted. | Implemented for P02 scope. |
| [AC-08](../ACCEPTANCE_CRITERIA.md) | Real Auth JWTs, PostgREST requests and actual effective grants. Learner rejects and operator comparison are recorded separately. | Local read prototype evidence. Actual P06 Tutor credentials and production exposure need revalidation. |
| [AC-15 prerequisites](../ACCEPTANCE_CRITERIA.md) | Local operation discovery, authentication, owner receipt read, cross-owner denial and administrative denial. See client-specific results. | Partial. ChatGPT and cross-device persisted write/read and receipt remain open. |
| [Security model](../SECURITY_MODEL.md), [P01 security](../p01/SECURITY_DESIGN.md) and [traceability](../p01/REQUIREMENTS_TRACEABILITY.md) | No administrative client path. The worker stays dormant. Reader authority is confined to two explicit-column, RLS-bound RPCs. | Implemented in P02 lab. Hosted TLS, rate limiting, remote identity exchange and operational review deferred. |
| [P01 event and transaction designs](../p01/EVENT_CONTRACT.md) | Retrieval reuses the P01 receipt helper. | Receipt projection implemented and locally verified. Atomic event submission, consent enforcement, replay, SRS, backups, imports, hosted capacity, and production cutover remain in their assigned work packages. |

AC-15 needs the actual required ChatGPT and Codex workflow across devices. It also needs committed writes, read-back and a verified receipt under the intended runtime credentials. The P02 fixture read establishes only prerequisites for that workflow.
