# Observation and attestation contract

The [Draft 2020-12 schema](schemas/v1/evidence.schema.json) references the unchanged P01 schemas locally. It defines transient capture, bounded proposal, validated evidence, attestation reference and retry/rejection results.

| Record | Binding |
| --- | --- |
| `p06-3-observation-v1` | Installation, authenticated owner, native Auth session, Client, exact study session, stable action/observation UUID, server exercise UUID, pinned activity and source, action, mode, medium, UTC instant, frozen local date, zone and offset. |
| Transient capture | Observation plus the actual UTF-8 answer when present. These bytes remain in the private interaction only. |
| `p06-3-assessment-proposal-v1` | Exact P01 v1 event shape. The trusted adapter selects the captured observation. Caller-supplied owner, turn and raw response have no fields in this envelope. |
| `p06-3-evidence-v1` | Retained observation metadata, exact event including revision and policy, verification scope, scheduling eligibility and exact introduction event where required. |
| `p06-3-attestation-v1` | Stable observation and event UUID, scope and policy, SHA-256 of the event and SHA-256 of the validated evidence document. Only `VALIDATED` or `ALREADY_VALIDATED` returns this reference, always with `write_authorized: false`. |
| `REJECTED`, `RECONCILE`, `PENDING` | Fixed reason codes. The result omits raw submissions, selectors, checkpoint data, claims and SQL errors. |

The capture clock belongs to the gateway. The database checks that UTC, frozen local date, IANA zone and offset agree with the provisioned context. SQL stores an independent issuance time. Observation stays at its original instant on exact retries. Zone changes require a reviewed settings and pending-evidence reconciliation path.

The adapter permits 64 accepted actions per isolated interaction and 1,000 UTF-8 bytes per learner message or answer. Schema-validated adapter documents have an 8 KiB compact UTF-8 ceiling. SQL caps retained JSONB at 12 KiB including its formatting. SQL computes each digest over UTF-8 PostgreSQL 17 `jsonb::text`. Object key order and JSON whitespace are insignificant. Optional fields and represented numeric scale can affect the text and digest. Keep these digests distinct from the P01 receipt's payload-only digest. A digest demonstrates equality under the named representation. Evidence qualification comes from the trusted capture, pinned source and validator. The authority keeps no bare hash of the short learner answer because its small search space makes a digest itself sensitive.

The private evidence authority has append and select access through three restricted functions. It has a fixed search path and a NOLOGIN, NOBYPASSRLS owner. Both tables use forced owner/login-context RLS. The disposable bootstrap alone provisions the restricted database login, scoped context and narrow Auth session access. The migration has no contexts or login, and the schemas have no ordinary learner/Data API grants. The authenticated learner's token never becomes a database operator credential.

## P06.4 handoff

A proposed save plan can reference only `LEXICAL_INTRODUCTION`, `LEXICAL_ENCOUNTER` and `OBJECTIVE_EXACT_FORM` attestations. Resolve them using a trusted private authority. Verify both digests, exact event, owner and installation, exact study session, source and dependencies. Check the approved policy and projector compatibility, current owned checkpoint and lifecycle, and expected owner and session revisions. A proposed assessment needs an already committed matching introduction and linked eligible schedule, or a qualified preceding dependency in an approved atomic plan. P06.3's evidence linkage alone supplies no committed introduction or schedule.

The later save-intent authority needs current verified learner intent, any required independently confirmed plan and operation, exact resource/client/Auth scope, stable ordered batch and event IDs, original observation fields, current consent version, expiry/revocation rules and an authorization check under the owner revision lock. A changed revision or event requires explicit reconciliation. Existing P06.3 proof cannot be rebound to the changed document. Independently check receipt and checkpoint read-back before reporting a write. Policy-compatible lifecycle and mixed-policy atomicity still need review. [Approved save contract](../../p03-1/SESSION_END_SAVE_CONTRACT.md) · [Prior integration dependencies](../p06-1/P06_INTEGRATION_DEPENDENCIES.md)
