# P05 requirements traceability

Status applies to the independently authorized local read path. Prior commits record the original event, transaction and replay tests.

| Requirement | Status and scope |
| --- | --- |
| FR-01, FR-10, AC-01 | PARTIAL. Exact candidate and checkpoint reads, scoped activity, unfinished item and next action. Cross-device routing and continuation lineage remain deferred. |
| FR-02–FR-04, AC-02 | VERIFIED_LOCAL for supported history. Exact session, first introduction, separate encounters/assessments and scoped source links preserve lexical POS, sense and normalizer version. Legacy mappings remain POLICY_BLOCKED. |
| FR-05, FR-06, AC-03 | VERIFIED_LOCAL for approved scheduled vocabulary. Due, overdue, count flags, unknown evidence and current state read from P04. The retrieval proof does not expand scheduling eligibility. |
| FR-07, AC-04 | PARTIAL. Genuine occurrences, stored recurrence groups and suspected/verified fields are readable. Production grouping, reopening, verified closure and retest behavior remain POLICY_BLOCKED. |
| FR-08 | PARTIAL. Track, unit and topic projections expose stored status and evidence counts. Production source and curriculum completion coverage remain POLICY_BLOCKED. |
| FR-09, AC-05 | PARTIAL. Text-only attempt history and evidence coverage preserve stored classifications. D12 cross-reference equivalence, verified grading and acoustic outputs remain POLICY_BLOCKED. |
| FR-11, FR-12 | PARTIAL. Bounded frozen-date raw metrics, known duration coverage, current-state analytics, overdue and error counts. Retention and verified accuracy remain POLICY_BLOCKED. |
| FR-13, FR-14, AC-12, AC-14 | DEFERRED. Legacy import, compensation, portability and privacy operator workflow are outside P05. |
| FR-15, AC-09 | PARTIAL. Explicit synthetic saves still use P03/P04 controls. Authorized reads work with save consent off. Production consent unavailable. |
| FR-16 | PARTIAL. Retrieval operations support their parameterized read use cases. Natural-language routes are deferred to P06. |
| FR-17, FR-18, AC-15–AC-17 | HOSTED_BLOCKED for remote authorization and cross-client verification. Versioned operation names and schemas available for P06 transport; P02 local read capability preserves its existing scope. |
| NFR-01, NFR-09, NFR-12, AC-08 | VERIFIED_LOCAL. Auth signature, expiry, live sessions, operation grants, owner-only joins, no administrative data-plane role and denied private schema/table access. Hosted resource and client binding stay HOSTED_BLOCKED. |
| NFR-02, AC-06 | VERIFIED_LOCAL for historical P03/P04 transaction scope, plus a real reader/writer overlap and stale-cursor refresh. |
| NFR-03, NFR-04, AC-11 | PARTIAL. Bounded pages, authenticated keysets, byte caps and representative local performance measured. Overall E2E acceptance and hosted workload still open. |
| NFR-05, AC-13 | PARTIAL. Local disk footprint and current published Free database limit compared. Hosted quota and longer retention projections not validated. |
| NFR-06, NFR-14, AC-19 | DEFERRED. Preserve historical local replay and backup evidence. Production rotation, recovery and upgrade acceptance remain P07/P08. |
| NFR-07, AC-10 | VERIFIED_LOCAL for retrieval of frozen observation tuples, learner-specific date defaults and calendar aggregation. Offline and production settings workflow deferred. |
| NFR-08, AC-07 | VERIFIED_LOCAL for P03/P04 policy-aware replay and P05 JSON Schema version. Replay excludes noncanonical bulk scale fixtures. |
| NFR-10 | DEFERRED. Existing conflict behavior preserved. Adapter outbox and reconciliation remain outside retrieval. |
| NFR-11 | PARTIAL. P05 authenticates against installation-specific state, keys and owner identity. P02.1B independent OAuth lab still passes its isolated proof. |
| NFR-13, AC-18 | HOSTED_BLOCKED. No computer-off or hosted authorization acceptance. |

See the [security and benchmark report](SECURITY_AND_QUERY_PERFORMANCE_REPORT.md) and [implementation report](P05_IMPLEMENTATION_REPORT.md).
