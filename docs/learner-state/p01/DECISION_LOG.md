# Decision log

| ID | Status | Decision or discrepancy | Gate |
| --- | --- | --- | --- |
| D01 | P01 design | Keep source authority in Git and canonical observed learner events in PostgreSQL. Add source references and submission batches to P00. Keep per-session and per-track relationships. | P02/P03 validate. |
| D02 | P01 design | Use per-owner locking and revision plus stable exact-batch retry. This resolves P00's ambiguous aggregate revision scope conservatively. Different devices writing unrelated events can still see a stale revision. | P03 measure/conflict test. |
| D03 | Requires owner decision | The same-day retest line prohibits stage growth but also names first independent assessment. Decide after-assisted eligibility and whether eligibility refers to the pre-assistance due date. | P04. |
| D04 | Requires owner decision | Freeze initial review counter, late first assessment, multiple independent failures per day, same-day successful rescheduling, and stage-5 last-advanced semantics. P00 clarification is proposed. | P04. |
| D05 | Requires owner decision | Confirm how to handle unknown imported SRS snapshots and when to schedule patterns. Pin Unicode casefold version and map keyless POS/sense, including source-specific lexical identity. A legacy checkpoint has no dependable complete event log. | P03/P04/P07. |
| D06 | Requires owner decision | P00 proposes optional standing consent. Keep deployed default off and separate consent command. Explicit request for save remains current practice. Decide consent evidence, duration and one-shot scope. | P03/P06. |
| D07 | Requires owner decision | P00 suggests Asia/Ho_Chi_Minh but has no timezone/settings-change event. Provision explicit timezone. Approve a future versioned settings workflow and use frozen event-local dates for reporting. | P02/P03. |
| D08 | Requires owner decision | Confirm durable error signature derivation, evidence to verify causes, and retest scheduling/closure. Current rules have no fixed non-vocabulary retest interval. | P03/P04. |
| D09 | Requires owner decision | Restrict compensations to approved classes and same identity. Review dependencies and resulting due-date effects. Decide privacy deletion scope, archive expiry and backup re-erasure. | P03/P07. |
| D10 | Designed only | Use the private Auth-based worker proposal. P00 says export owner-authorized and also describes operator-only accident controls. Proposed flow lets owner authorize the request and requires the dedicated operator job to execute it. Runtime gateway/client capabilities remain unverified. | P02/P06/P07. |
| D11 | Requires owner decision | P00 performance/size and backup targets are proposed. Confirm query/date span caps, calendar boundaries, weekday cutoff, retention denominator and historical accuracy denominator. Verify Free capacity, measured p95 and RPO/RTO before cutover. | P04/P05/P07/P08. |
| D12 | Requires owner decision | Establish scope identity for unseen vs repeat across different Git commits, supported rubric criteria and optional evidence-unit rollup for a topic. P00 logical scores alone cannot establish allowed grading. | P03/P05. |
| D13 | Reconciled | P00 architecture says no P00 DDL. The explicit P01 request authorizes local synthetic DDL drafts. The P00 audit's privilege observation is historical. Its documents and archive remain untracked in this checkout. | Review P00 inputs with the draft. |
| D14 | Requires owner decision | Pick the default resume selection when multiple sessions are active or unfinished. P01 returns matching explicit session or presents eligible sessions by latest revision. Decide whether session reopen requires a new session. | P03/P06. |
| D15 | Designed only | The learner-local date is validated from a frozen offset in SQL. P03 validates the named zone and actual offset as accepted by the approved profile policy, including DST overlap. | P03/P04. |
| D16 | Reconciled | P00 said append-only and also asked for user deletion. Keep ordinary event history append-only. Use isolated operator erasure, including backup handling, on explicit authorization. | P02/P07. |

## P03.1 owner approval

The owner approved the entries below in the P03.1 instruction. The original rows record P01's dispositions. Use [learning-policy-v1](../p03-1/APPROVED_LEARNING_POLICY_V1.md) for the approved semantics and the [freeze report](../p03-1/P03_1_POLICY_FREEZE_REPORT.md#residual-decisions-and-gates) for unresolved details.

| Decision | P03.1 disposition |
| --- | --- |
| D03, D04 | S01–S15 approved. A later same-day independent success after assistance cannot advance. Each valid failure counts as a lapse. A delayed first assessment initializes Stage 0. Stage 5 saturation leaves the prior advancement date intact. |
| D05 | Preserve key identity by expression, POS and sense with pinned normalization and typed items. Reconcile ambiguous keys. Preserve unknown legacy review history. |
| D06 | Revised approval. Manual Save and Session-end Save available by policy. Explicit session end is save intent for its observed outcomes. Explicit no-save overrides. Auto-save is opt-in and defaults off. Require trusted action, exact scope and any client confirmation. |
| D07 | Explicit learner-specific IANA zone, frozen observation fields and separate receipt time. Changes require a controlled workflow. |
| D08 | Track individual occurrences and supporting evidence. Require independent new-context evidence before resolution and reopen established groups on recurrence. Signature and sufficient closure details remain open. |
| D09 | Preserve append-only history. Corrections require authorized compensation and dependency validation. Automated execution remains disabled. |
| D12 | Preserve grading provenance and coverage. Reconcile exposure across refs. Curriculum-specific evidence governs completion. |
| D14 | Use ACTIVE, PAUSED and terminal CLOSED. Present eligible matches when ambiguous and link continuation to the previous checkpoint. |
