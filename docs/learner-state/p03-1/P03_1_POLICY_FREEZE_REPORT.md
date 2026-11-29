# P03.1 policy freeze report

## Approval and baseline

The owner's P03.1 instruction approved D05, revised D06, D07, D08, D09, D12, D14 and S01–S15. The revised D06 supersedes the earlier explicit-save-only baseline for the future v2 runtime. The approval is for policy. The existing evidence, scheduling and client gates still determine which behavior can be enabled. [Policy v1](APPROVED_LEARNING_POLICY_V1.md) · [Decision record](../p01/DECISION_LOG.md)

The P03 baseline is commit `b043d2614e4cb5f6beccc5a58e93ff3cd163cd5a` on `feat/v2-learner-state-p03`, with parent `484b433da7573a48b4d7cac3bb276549fc2a66d2`. All 16 committed blobs match the previously recorded SHA-256 manifest below. The P03.1 policy files and shared records follow in a documentation-only commit. The prior owner action to confirm the P03 baseline is resolved. Use the commit containing this report as the parent for isolated P04 work. [P03 implementation report](../p03/P03_IMPLEMENTATION_REPORT.md#baseline)

### Inputs verified

- Read the seven checked-out P00 documents and compared them with `IELTS_v2_P00_Architecture.zip`. Before this freeze, each checkout difference was a P02.1B amendment. The archive SHA-256 is `35602aa739c954b506ec084ab01b68735d8a4f51bd6c00c3863d5ac618270b0e`. [Architecture](../ARCHITECTURE.md) · [Requirements](../REQUIREMENTS.md) · [Acceptance criteria](../ACCEPTANCE_CRITERIA.md) · [Data contract](../DATA_CONTRACT.md) · [Audit](../EXISTING_STATE_AUDIT.md) · [Roadmap](../IMPLEMENTATION_ROADMAP.md) · [Security model](../SECURITY_MODEL.md)
- Read P01 decisions, event and transaction contracts, physical schema, local progress examples, SRS storage/fixtures and v1 JSON Schemas. [Decisions](../p01/DECISION_LOG.md) · [Events](../p01/EVENT_CONTRACT.md) · [Transactions](../p01/TRANSACTION_DESIGN.md) · [SRS storage](../p01/SRS_STORAGE_AND_FIXTURES.md) · [P01 migration](../../../supabase/migrations/20261129023954_p01_learner_state.sql) · [Progress templates](../../../progress/templates/)
- Reviewed the Tutor, setup, adapter, pedagogy, intent and grading rules. The governing v1 policy is recorded in design documents. Runtime adoption is deferred to P06 and cutover. [Tutor](../../../TUTOR.md) · [Local adapter](../../../AGENTS.md) · [Setup](../../../SETUP.md) · [Chat progress](../../../rules/github-progress-sync.md) · [Pedagogy/SRS](../../../rules/pedagogy-and-srs.md) · [Routing](../../../rules/intent-routing.md) · [Evidence-first feedback](../../../rules/evidence-first-feedback.md) · [Material retrieval](../../../rules/material-retrieval.md)

### Committed P03 manifest

SHA-256 over the bytes at each repository-relative path. The retained P03 runner and reports remain historical evidence.

```text
86dde86ce0a9ffdec9f5cd851e017fc0da604e5b3c8e0a8fc2e6f4dde8ecbff1  docs/learner-state/p03/EVENT_PROJECTION_MATRIX.md
791cf861581413747128e8eb008a6ccc28d5eeadcfe4ff94c35cabd682bdeb32  docs/learner-state/p03/P03_IMPLEMENTATION_REPORT.md
e879d00c4e029377f01c7fff30c2e5932bef4a2d970fa121c7c011b3e70d4dea  docs/learner-state/p03/P03_REQUIREMENTS_TRACEABILITY.md
4568cfa2612eee30b4131bcf01055e8dc4749d8de6867078156ff20b59d55220  docs/learner-state/p03/POLICY_DECISION_CHECKPOINT.md
772aaf95e3d60786abcc62504067b822f1422430ce2e35a09102a1d48368a2c7  docs/learner-state/p03/PROGRESS_ENGINE_DESIGN.md
17faea3d7693cc57c241ca3c8748b3bef802497246a72714af1ff1cc6f61eac9  docs/learner-state/p03/REPLAY_AND_RECOVERY_REPORT.md
ff41b7f9e1c0bf5bafa2f458b8230f2b116e1dbec04a8821ebed1812b8d4b8b6  docs/learner-state/p03/SECURITY_AND_CONCURRENCY_REPORT.md
46657567e4c4b4350d15d8753243172b9f626bde8fc04c66d9d3014d8c6805f4  docs/learner-state/p03/TRANSACTION_AND_IDEMPOTENCY_CONTRACT.md
ca2a41869675d2ea8473b3021b7a1838decc4d620413e52b04ad3fb7ae69e20a  docs/learner-state/p03/schemas/v1/batch-response.schema.json
754fbb6866cba54c540e651baca9e55a04a6508d05c0db8d7033e8b344153a7c  supabase/migrations/20261129092921_p03_progress_engine.sql
9f5dc78ba4e55f229b312e00fecf21b2c011e86f7e62def00de9a0ec4fd7d072  supabase/p03/compose.yaml
2f84159474378ff760987dce213a3e281425261dfacfc7fa432a3134e98b8d54  supabase/p03/replay.sql
ba42dc390a957c3ebac19fe71b704cdc0a5b00e6f460881639336ce6436bacd8  supabase/tests/p03_auth_grants.sql
853e21a04f6012c348e596c356dbbb888f73c76c3f8c506791f959bbe03f750a  supabase/tests/p03_fixtures.sql
b16bcbb9113edef42e596af814a5b6261da951d5704e7469bb8deeff10f68a99  supabase/tests/p03_http.py
6e3e83808e9e0aa5b2166f7d4244cbf1d73d3b816994f7309e5114cb3840ef09  supabase/tests/run-p03.sh
```

## Policy reconciliation and implementation map

P03 currently accepts 11 types in its isolated synthetic build and rejects five. It relies on a fixture operator for prevalidated source scope, evidence and exact save intent. The following are requirements for subsequent work. Existing P01 event/receipt shapes and P03 fixtures remain historical contracts. Changes beyond an existing shape require a versioned extension. [P03 projection matrix](../p03/EVENT_PROJECTION_MATRIX.md) · [P03 transaction design](../p03/TRANSACTION_AND_IDEMPOTENCY_CONTRACT.md) · [P03 security evidence](../p03/SECURITY_AND_CONCURRENCY_REPORT.md)

| Policy and existing discrepancy | Events and projections | Required change and acceptance |
| --- | --- | --- |
| D03/D04. Tutor prose permits a reading of “first independent” after assistance. P01 has draft alternatives. P03 refuses scheduled introductions and assessments. | `ITEM_INTRODUCED`, `ITEM_REENCOUNTERED`, `ITEM_ASSESSED`. Learning items, citation, vocabulary state, assessment history and receipts. | P04 adds deterministic version dispatch, initialization and reducer/projector. Use prior actual assessment history and frozen local day. Add owner-scoped grants for state/history and their replay checks in the isolated runtime. Retain the synthetic projector. AC-03/07/10, R01–R27. |
| D05. P03 uses a synthetic ASCII-only key validator. P01 has kind and lexical fields but lacks production identity adjudication. | `ITEM_INTRODUCED`, `ITEM_REENCOUNTERED`. Item, citation, first membership and retained encounter. | Use the pinned normalizer and adjudicate kind/POS/sense conflicts before writes. Verify compatible owner-scoped source relationships and cross-client dedup; keep unknown legacy history. Pattern eligibility and legacy mappings stay gated. AC-02/12, P08–P09. |
| D06. Deployed Tutor adapters save by explicit consent. P03 accepts only exact synthetic grants, stamps `explicit` and rejects `CONSENT_CHANGED`. Its v1 batch reply is fixed to `p03-synthetic-v1`. | All permitted session-scoped learning events, final `SESSION_CLOSED`, separate `CONSENT_CHANGED`. Ledger, mandatory projections, consent/version/provenance metadata, ordered receipts and bounded report. | Add trusted issuance, operation-specific transaction authorization and revocation under lock. Version the response for approved policies while retaining old receipts. Maintain stable observation-level dedup and a durable plan for oversized saves. The current RPC does not enforce a session-end manifest or grant scope. P06 must test actual client confirmations and no-write paths. AC-06/07/08/09/15, P01–P07, P17–P20. |
| D07. P03 validates a configured zone and freezes event-local fields. Its test directly reprovisions a profile, which is only fixture evidence. | Common event envelope and server receipt. Profile timezone setting through a future, separately authorized operation. | Keep UTC chronology and frozen local dates. Design controlled, audited timezone epochs and pending reconciliation before exposing setting changes. AC-10, P10–P11. |
| D08. P03 accepts synthetic open groups and excludes verified causes/corrections and retests. It refuses matching occurrences against resolved groups. | `ERROR_OBSERVED`, `ERROR_RETESTED`. Groups, occurrences, retests and linked evidence. | Add validated cause/correction support, durable grouping, supported retest history and recurrence reopening. Require independent transfer for closure. Decide how later verified evidence can reference an earlier observation without rewriting it. AC-04, P12. |
| D09. V1 reserves compensation shape but P03 rejects execution. Current `CORRECTION_APPLIED` payload has no dedicated evidence member for a void. | `CORRECTION_APPLIED` plus target lineage and affected projections. `LEGACY_BASELINE_IMPORTED` is separate. | Define allowed classes and evidence binding, verify dependency-aware replay and preserve original receipts. Keep automation disabled. P07 handles import, privacy and recovery separately. AC-12/14, P16. |
| D12. P03 only records text observations. Its unseen/repeat check uses exact source-ref equality, which can split equivalent scopes. Its completion gate uses a synthetic required-item set. | `ATTEMPT_RECORDED`, `TRACK_SELECTED`, `UNIT_PROGRESS_UPDATED`, `TOPIC_PROGRESS_UPDATED`. Attempts/items, scope, coverage, track/unit/topic state. | Resolve pinned equivalent material and curriculum rules. Add a versioned representation if needed for unresolved exposure and explicit estimate status. P01 has `qualitative`, `unverified` and `unassessed` but lacks typed `estimated` and unknown attempt type. Preserve unavailable dimensions. Distinguish curriculum-required evidence from a submitted response alone. AC-01/05, P13–P14. |
| D14. P03 lookup accepts a UUID or returns up to 20 candidates by revision, without verified topic filters or explicit predecessor fields. P03 lifecycle rejects ordinary events against a paused session. | `SESSION_OPENED`, `SESSION_PAUSED`, `SESSION_RESUMED`, `SESSION_CLOSED`. Checkpoint, lifecycle, revisions and continuation lineage. | Add trusted skill/topic candidate resolution and versioned predecessor session/checkpoint linkage. Reconcile paused late work before close. Source an authoritative structured session log from the checkpoint and linked committed observations/receipts. Ensure final check of all required projections without treating closure as curriculum completion. AC-01/06, P02/P04/P07/P14–P15/P19–P20. |

P03 replay refuses vocabulary state, review history, error retests and non-synthetic or non-explicit events. Add versioned replay dispatch and full hashes/counts for each newly enabled projection. Keep existing receipt identity and exact retries. Clone replay and direct RPC checks must expand with every enabled operation. [P03 replay report](../p03/REPLAY_AND_RECOVERY_REPORT.md) · [P03 replay SQL](../../../supabase/p03/replay.sql)

## Residual decisions and gates

| Owner or package | Open item and impact |
| --- | --- |
| P04 | Specify the reducer implementation version, state/history integration, schedule eligibility inputs and versioned replay. Use fixtures for explicitly eligible vocabulary and defer unresolved pattern and legacy policies. |
| D05 / P07 | Approve identity mappings for keyless, paired, conflicting and legacy records. Decide broader schedule eligibility for non-vocabulary items and how unknown SRS baselines are reconciled. |
| D06 / P06 | Prove each client's independent intent/confirmation path and private authority. Review grant duration, evidence retention, revoke and recovery behavior, and any durable multi-batch store. Keep client writes unavailable until verified. |
| D07 / P06 | Approve settings authorization, versioning, effective boundaries and reconciliation of captured events that cross a zone change. |
| D08 | Decide signature taxonomy, canonicalization, match/reopen adjudication and sufficient closure thresholds after independent transfer. No automatic group resolution or mandatory non-vocabulary retest interval is approved. |
| D09 / P07 | Approve compensable target classes, dependency review, evidence representation, and rebuild/replay behavior. Approve privacy/export/backup controls separately. |
| D12 / P05–P06 | Decide stable scope identity and fingerprinting for changed content, verified grade/coverage representation, evidence modalities/rubrics, and authoritative per-curriculum unit and topic completion criteria. |
| D14 / P06 | Decide how to store and read continuation linkage and exact checkpoint identity, and surface scoped candidates and paused-work reconciliation. |
| D10/D11/D16 / P05/P07/P08 | Export/deletion, query and retention denominators/limits, quotas and backup goals retain their prior gates. |

`P02_1B_BLOCKED`, `S1_BLOCKED` and `WAIT_FOR_UPSTREAM` remain active. The stock issuer lacks verified atomic code consumption, replay-safe refresh and final revocation. The S1 candidate still needs strongly consistent grant-state transitions and multi-location hosted validation. Hosted resource binding, issuer and callback compatibility, the trusted HTTPS consent path, the hosted RPC permission boundary, and actual client entitlement and cross-client verification remain open. Production consent and hosted authorization are unavailable. AC-11 remains open for performance acceptance, and AC-15 remains open for actual restricted ChatGPT and Codex writes, receipt recovery and read-back. These gates do not prevent isolated P04 work with explicitly eligible vocabulary fixtures. [P02.1B report](../p02-1/p02-1b/P02_1B_IMPLEMENTATION_REPORT.md) · [Acceptance criteria](../ACCEPTANCE_CRITERIA.md#p021b-distribution-acceptance-additions)

## Exact files affected

| Path | Change |
| --- | --- |
| `docs/learner-state/p03-1/APPROVED_LEARNING_POLICY_V1.md` | Owner-approved policy and versioned lexical identity. |
| `docs/learner-state/p03-1/SESSION_END_SAVE_CONTRACT.md` | Trusted authorization, transaction, recovery and reporting contract. |
| `docs/learner-state/p03-1/SRS_TRANSITION_SPECIFICATION.md` | Rule order, state updates and replay expectations. |
| `docs/learner-state/p03-1/POLICY_ACCEPTANCE_FIXTURES.md` | Deterministic SRS and cross-policy acceptance cases. |
| `docs/learner-state/p03-1/P03_1_POLICY_FREEZE_REPORT.md` | Baseline, reconciliation, validation and disposition. |
| `docs/learner-state/ARCHITECTURE.md` | Versioned policy architecture addendum. |
| `docs/learner-state/REQUIREMENTS.md` | Approved requirements traceability. |
| `docs/learner-state/DATA_CONTRACT.md` | Link from the draft edge rules to the approved version. |
| `docs/learner-state/ACCEPTANCE_CRITERIA.md` | Fixture and acceptance-stage linkage. |
| `docs/learner-state/IMPLEMENTATION_ROADMAP.md` | P03.1 handoff and baseline gate. |
| `docs/learner-state/p01/DECISION_LOG.md` | Owner approval record after the historical P01 decisions. |

## Validation and disposition

| Command or check | Exit | Result |
| --- | --- | --- |
| `bash supabase/tests/run-p03.sh` | 0 | 80 named PostgreSQL/GoTrue/PostgREST checks. Verified atomicity, exact retries, receipt recovery, stale revisions, writer isolation, consent, restricted SQL permissions, forced RLS, event availability and lifecycle. Two clone replays matched counts and hashes for 14 relations with 318 events and 36 batches. Replay refused the source database, a projection mismatch and a missing canonical event. |
| `bash supabase/tests/run-p01.sh` | 0 | PostgreSQL constraints and query-plan checks passed, including schema validation. |
| `python3 supabase/tests/validate_p01_schemas.py` | 0 | All 16 event types, 28 negative cases, the committed envelope and receipts passed. |
| Policy specification check with Python 3.12 | 0 | 27 SRS vectors and all S01–S15 rules, 20 policy fixture mappings, three Unicode normalization cases, five civil-time cases, 76 relative documentation links and anchors, and all 16 hashes against the committed blobs and working tree. |
| `gitleaks dir --redact=100` and `gitleaks git --staged --redact=100` | 0 | Scanned both commit inventories and staged diffs. Privacy review found only synthetic fixture addresses. |
| `git diff --cached --check` | 0 | Both staged diffs passed. |

P02, P02.1 and P02.1B regression evidence was reviewed at the unchanged parent. The recorded runs of `bash supabase/tests/run-p02.sh --codex`, `bash supabase/p02-1/pilot.sh diagnose` and `bash supabase/p02-1/p02-1b/run.sh` exited 0 with 70 SQL assertions and 95 named checks, 38 diagnostic checks and 111 named checks, respectively. P03.1 changes documentation only. [P02 security results](../p02/SECURITY_TEST_REPORT.md) · [P02.1 connectivity results](../p02-1/CONNECTIVITY_TEST_REPORT.md) · [P02.1B review handoff](../p02-1/p02-1b/P02_1B_IMPLEMENTATION_REPORT.md#external-review-handoff)

The policy checks verify expected SRS transitions against the written specification. P04 still needs the reducer, versioned dispatch, state and history integration, and commit and replay tests. Production enablement remains subject to the gates above.

`P03_1_READY_FOR_P04`
