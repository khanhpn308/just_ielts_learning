# P04 requirements traceability

| Requirement | Local implementation and check | Scope |
| --- | --- | --- |
| S01–S15, R01–R27 | [Individual transition assertions](SRS_TRANSITION_TEST_REPORT.md) | VERIFIED_LOCAL for eligible synthetic vocabulary. |
| D05, AC-02 | P09 normalized keys in the committed projections, separate POS/sense, original membership, re-encounter source and identity checks | PARTIAL. General corpus mappings, patterns and legacy reconciliation are open. |
| D03/D04, AC-03 | Initialized schedule, all stage boundaries, first/due/early/assisted/failure transitions, count and advancement flags | PARTIAL. SRS mutations cover eligible vocabulary. P05 owns retrieval, including due ordering and overdue disclosure. |
| AC-06 | Exact retries, lost-response receipt read, changed-ID conflict, two real competing writes, no duplicate review | VERIFIED_LOCAL for the P03/P04 synthetic boundary. |
| AC-07 | Atomic batch, failed projection/deferred constraint rollback, versioned clone verification | PARTIAL. Legacy import and imported replay are deferred. |
| AC-08 | Live session, private exact intent, restricted RPC, direct table denial, owner-scoped projection and proof | VERIFIED_LOCAL for isolated synthetic credentials. Hosted scope remains blocked. |
| D06, AC-09 | Exact synthetic authorization and existing receipt access after revocation | POLICY_BLOCKED for production consent. The P06 adapter, separate authenticated confirmation, session-end plan and auto-save remain open. Atomic plans combining lifecycle and P04 assessment need a compatible versioned dispatch. |
| D07, AC-10 | Vietnam and UTC midnight, leap day, year-end, DST overlap, repeated frozen dates, chronology conflicts and clone reconstruction | PARTIAL. Controlled timezone changes use an operator fixture. The production settings workflow is deferred. |
| P01 event, receipt and storage v1 | Existing wire/storage shapes, owner-scoped FKs, frozen calendar values, existing v1 receipt metadata and new batch policy discriminator | VERIFIED_LOCAL for supported policy/event combinations. |
| P03 transaction invariants | Original P03 suite, same RPC, owner revision lock, append-only ledger, projection and receipt atomicity, historical policy dispatch | VERIFIED_LOCAL. |
| AC-11 | Local loopback measurements and small-table query plans | NOT_TESTED at the acceptance workload. |
| AC-15 | Actual restricted hosted cross-client writes and receipt/read-back | HOSTED_BLOCKED. |

## Follow-on decisions and dependencies

- P05 needs owner-scoped due/review retrieval, stable ordering, safe pagination and review counts scoped by the policy and frozen local date. The existing P02 read-only client path remains on its existing contract.
- Eligibility and source-specific POS/sense reconciliation remain open for ambiguous vocabulary, collocations, paraphrases and patterns. Legacy snapshot mapping and unknown counters belong to P07. D08 grouping and retest decisions and D09 compensation rules remain open.
- Adapter fixtures P01–P07 and P17–P20 remain open at the workflow level. P08–P11 have local P04 evidence for their applicable database portions. P12–P16 include policy outside P04.
- Preserve `P02_1B_BLOCKED`, `S1_BLOCKED` and `WAIT_FOR_UPSTREAM`. The exact hosted resource binding, OAuth issuer/callback compatibility, consistent grant-state transitions, replay-safe refresh/final revocation, HTTPS consent path, deployment permissions and actual client entitlement remain open.

[Acceptance contract](../ACCEPTANCE_CRITERIA.md) · [P03.1 status and remaining decisions](../p03-1/P03_1_POLICY_FREEZE_REPORT.md)
