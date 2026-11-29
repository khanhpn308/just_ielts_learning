# Requirements traceability

Use the row IDs in the [test plan](TEST_PLAN.md). **Implemented** means present in the draft artifact. **Locally validated** means exercised on isolated PostgreSQL or with the JSON Schema validator. **Designed only** means behavior or contract specified for later implementation. **Deferred** means a later package owns execution. **Requires owner decision** means a proposal needs approval. **Blocked** applies to production-client evidence until a suitable restricted runtime exists.

## P00 requirements

| Requirement | Physical objects, indexes or contracts | P01 status and tests | Later |
| --- | --- | --- | --- |
| FR-01 | Profiles; sessions and track/unit checkpoint; `sessions_resume_idx`; lifecycle events | Implemented, locally validated DB-04, DB-06. Exact cross-device resume designed only. | P03/P06, D14 |
| FR-02 | Items, sources, event session FK; one-introduction index; three item events; optional vocabulary state | Implemented, locally validated DB-01 to DB-05. | P03/P04, D05 |
| FR-03 | `items_first_date_idx`, `items_first_session_idx`, `events_session_idx` | Implemented, locally validated DB-04/05; retrieval examples only. | P05 |
| FR-04 | Owner/key PK, escaped components CHECK, source uniqueness and normalization version | Implemented, locally validated DB-01 to DB-03. Normalizer approval required. | P03/P07, D05 |
| FR-05 | Vocabulary state, policy versions, review history, `review_item_idx`, `ITEM_ASSESSED` | Implemented, locally validated DB-10/11/12. Scheduling designed only. | P04, D03–D05 |
| FR-06 | `vocabulary_due_idx`, due/count examples, read contract | Implemented, locally validated DB-20. API limits deferred. | P05 |
| FR-07 | Error groups, occurrence/retest links, date/group indexes, cause CHECK, error event schemas | Implemented, locally validated DB-13/15. Closure requires owner decision. | P03/P05, D08 |
| FR-08 | Track state, track/unit and topic PKs, completion evidence CHECK, three progression schemas | Implemented, locally validated DB-14. Evidence validation deferred. | P03 |
| FR-09 | Attempts, attempt items, source ownership, dates, verified count/rubric checks, `ATTEMPT_RECORDED` | Implemented, locally validated DB-12/15/19. Scope and scoring eligibility deferred. | P03/P05, D12 |
| FR-10 | Session fields plus ledger links, `events_session_idx`, lifecycle events | Implemented, locally validated DB-04/05/06. Lifecycle reducer deferred. | P03 |
| FR-11 | Day-leading indexes, bounded half-open aggregation queries | Designed only at API layer. SQL shape locally validated DB-20. | P05/P08 |
| FR-12 | Review failure index, scoped accuracy, occurrence counts, error retest history | Designed only. DB-13/19 enforce basic evidence separation. | P04/P05, D08/D11 |
| FR-13 | Import batch unique fingerprint, import event variants, optional legacy IDs/history | Implemented, locally validated DB-16. Importer deferred. | P07, D05 |
| FR-14 | Correction FK, compensations and distinct export/erasure boundary | Designed only. DB-18 validates protection from ordinary mutation. | P03/P07, D09/D10 |
| FR-15 | Standing consent defaults false, consent basis/version and change event | Implemented as storage/shape. Transaction enforcement deferred. | P03/P06, D06 |
| FR-16 | Bounded resume/due/errors/recap/summary/save/receipt interfaces | Designed only. Natural-language runtime integration deferred. | P06 |
| NFR-01 | Private schema, worker, forced RLS, owner FKs, receipt grants | Implemented, locally validated DB-09/18. Hosted proof deferred. | P02/P06 |
| NFR-02 | Event PK, receipt hash, per-owner sequence, batch ordering, lock protocol | Implemented, locally validated DB-07/08/18. Atomic replay/locking deferred. | P03 |
| NFR-03 | Query definitions, limits and cursor design | Designed only. SQL examples smoke-tested DB-20. | P05/P08, D11 |
| NFR-04 | Due and monthly plans and workload specification | Locally validated DB-20 at fixture size. Scale targets deferred. | P08 |
| NFR-05 | Bounded evidence/reference sizes; quota test plan | Implemented size bounds, quota measurement deferred. | P08 |
| NFR-06 | Encrypted backup, Free export procedure and isolated restore plan | Designed only. RPO/RTO require owner decision. | P07, D11 |
| NFR-07 | UTC timestamp, local date, offset, unknown imports, separate receipt | Implemented, locally validated DB-16/17. IANA validation deferred. | P03/P04, D15 |
| NFR-08 | Versioned policy/contract metadata, event order and typed baseline | Implemented physical metadata, replay designed only. | P03/P04/P07 |
| NFR-09 | Unlinked CLI scaffold, local runner and no production writes | Implemented P01 scope, approval required for remote operations. | P02/P08 |
| NFR-10 | Stable batch/events, receipt helper, offline reconciliation design | Locally validated receipt ownership DB-18. Pending/outbox deferred. | P03/P06/P07 |

## P00 data contract

| Section | P01 mapping | Status |
| --- | --- | --- |
| Ownership and identity | 19-table migration and dictionary, 55 FKs, Auth anchor, pinned source refs, stable UUIDs and escaped key, import provenance | Implemented and DB-01/02/03/06/09/15/16 validated selected constraints. Git validation and collision adjudication deferred. |
| Entity grains | Database design and ERD show all 16 P00 grains and three additions, including source, policy and submission metadata | Implemented. P03 materializes effective state. |
| Event types and application | Six v1 schema files, `events_payload_v1_check`, receipt helper, owner-scoped batch indexes, replay/correction protocol | Implemented wire and DDL, DB-07/08/12/18 validated. P03 transaction/correction behavior deferred. |
| SRS and edge clarifications | Policy seed, vocabulary/review projections, decision table, `fixtures/srs-cases.json` | Implemented storage, DB-10/11/17. P04 reducer tests deferred, D03–D05 require decisions. |
| Read contract | Index plan, prepared queries and receipt helper, bounded response statuses | SQL examples validated DB-20, general API designed only for P05/P06. |
| Analytics definitions | Day/session item membership, due counts, verified denominator, distinct review/retest counts, unseen vs repeat | Designed only at product layer. Query skeleton validated DB-20. P04/P05 settle retention eligibility. |

## P00 security model

| Control or gate | Physical proof or design | Status |
| --- | --- | --- |
| Administrative connector is privileged and separate | Access draft, private worker, security design | P00 role evidence preserved. P02/P06 verify actual architecture. |
| Authenticated and scoped learner API; no direct SQL | Disabled local Data API, deny client grants, allowlist and client capability design | DB-18 locally validated. Actual Tutor integration blocked until P06 verifies a restricted client. |
| RLS and function boundaries | Owner FKs, forced RLS, restricted invoker helper and grants | DB-09/18 locally validated. Real JWT claims, Authenticator membership and privileged-function review deferred P02. |
| Token replay and revocation | Issuer/audience/signature/expiry and revocation plan | Designed only. P02/P06 test missing or expired credentials. |
| Secrets, TLS, budgets, logs and inert source input | No credential seed, local-only config, note/payload bounds and gateway policy | Bounds implemented. P02/P06 exercise TLS, timeouts, rate limits and injection in execution path. |
| Consent and hypothetical activity | Default off, separate event/metadata and evidence-first transaction rule | Stored representation implemented. P03/P06 enforce intent. |
| Duplicate/lost response and stale offline | Event PK/hash/revision, receipt helper and conflict plan | DB-07/08/18 locally validated structural boundary. P03/P07 execute retries, offline and recovery. |
| Accidental overwrite, privacy erasure and backup | Append-only worker grants, distinct operator path, expiry and restore plan | DB-18 locally validated write/delete denials. P07 and owner decide retention and verify restoration. |

## P00 acceptance criteria

| ID | P01 evidence | Remaining gate |
| --- | --- | --- |
| AC-01 | DB-04/14 session and track storage | P03 event/track invariants, P06 second device |
| AC-02 | DB-01 through DB-05 identities, sources, sessions and event types | P03 projected unique membership, P05 tool behavior |
| AC-03 | DB-10/11/17 and P04 fixtures | P04 reducer and explicit owner policy freeze |
| AC-04 | DB-13/15 separate occurrences and cause/attempt evidence | P03 status/retest rules, P05 recurrence reports |
| AC-05 | DB-12/19 gates for provisional fields and verified counts | P03/P05 actual rules for unseen, repeat, audio and rubric eligibility |
| AC-06 | DB-07/08/18 uniqueness/hash and private receipt | P03 real idempotency, same revision races and timeout recovery |
| AC-07 | Transaction protocol and batch completeness design | P03 invalid-event rollback and deterministic rebuild |
| AC-08 | DB-09/18 local SQL roles and owner access | P02/P06 actual JWT, privilege and client isolation |
| AC-09 | Draft consent metadata and event | P03/P06 observed-only, explicit intent and revocation |
| AC-10 | DB-17 UTC and Vietnam boundaries | P03/P04/P07 replay and offline pending evidence |
| AC-11 | DB-20 small executable queries and scale plan | P05/P08 bounded slices, 20k/100k/10k/2k and p95 |
| AC-12 | DB-16 physical import behavior and null preservation | P07 dry run, repeat import, conflict handling and restore |
| AC-13 | Local-only P01, quota/capacity plan | P08 actual database bytes and quota, P02/P08 environment review |
| AC-14 | DB-18 ledger write/delete protections and correction contract | P03/P07 correction/export/erasure procedures |
| AC-15 | Restricted role design and local test | P06 real ChatGPT and Codex restricted access, P09 independent disposition |

P01 adds design artifacts and synthetic checks. P00 owner review and P09 independent acceptance remain separate gates.
