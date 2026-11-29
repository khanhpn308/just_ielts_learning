# P00 — Implementation Roadmap

All work packages must use pinned sources, scoped changes, acceptance evidence and explicit blockers. English agent-facing documentation using short directive sections. Build in local/dev with synthetic data first; deployment requires owner approval. Preserve the current learning workflow until cutover.

| WP | Agent / scope | Required outputs / gate |
|---|---|---|
| P00 | Architect; read-only repository and DB metadata | Seven design docs, baseline, risks, requirements, decision log; owner review |
| P01 | Codex; schema design, no live deployment | ERD, physical schema/migration drafts, versioned event contract, constraints, index design, test fixtures and traceability; verify CLI commands before creating migration files |
| P02 | Codex/operator; infrastructure and access | Local or isolated test environment, Auth, private schema, grants, RLS, gateway prototype, negative access tests; owner approves any remote application |
| P02.1B | Architect / operator; universal OAuth and hosted MCP feasibility | Reconcile distributed requirements. Verify resource and RPC authorization in isolated installations. Gate hosted proof on OAuth conformance and owner approval. |
| P02.1C | Owner / operator; authenticated multi-client pilot | Close issuer and consent prerequisites, authorize an isolated Free-tier pilot, then record actual per-client discovery, authorization, reads and denials. Any synthetic write pilot requires separate approval. |
| P03 | Codex; universal Progress Engine | Transactional event submission, receipts, revision/lock handling, projections/rebuild, session lifecycle, conflict tests |
| P04 | Codex; deterministic SRS Engine | Deterministic versioned reducer, fixed clock fixtures for all stages/outcomes/same-day/timezone/late events; no unexplained policy drift |
| P05 | Codex; selective Retrieval Engine | Due queue, item/session recap, errors, progress/analytics, indexed query tests, pagination and response-size bounds |
| P06 | Codex + operator; multi-platform Tutor adapters | Validate each target separately against the shared MCP contract. Test supported read and write paths. Stage adapter cutover behind migration and independent acceptance |
| P07 | Codex/operator; self-hosted installation and upgrades | Version install, upgrade, credential rotation, backup and restore. Preserve import dry-run, conflict reconciliation and explicit owner import approval |
| P08 | Codex; cross-platform and independent-deployment end-to-end | Test clean installs, hosted computer-off access, cross-client write and receipt read-back, synthetic scale, privacy, recovery and cutover |
| P09 | Independent auditor (e.g. Gemini) | Read-only/non-destructive audit, independently derived test cases, severity and evidence, PASS/PASS_WITH_LIMITATIONS/FAIL. No canonical edits. |

## Cutover / rollback
1. Keep legacy adapters active while developing. Do not dual-write to two canonical stores.
2. Freeze legacy writes during owner-approved import; export copies and manifest. Dry-run without writes, normalize, preserve origin and unknowns. Import as versioned baseline events, not invented granular reviews. Reconcile IDs and conflicting states manually.
3. Verify counts, checksums, source references, last known state and due dates; record approved baseline revision.
4. Switch router and instructions only after P06/P07/P08 validation and P09 disposition accepted by owner. Enable one canonical backend. Mark prior stores archival/outbox.
5. On failure, stop cloud writes and preserve committed receipts and pending events. Roll back adapter version using approved checkpoint/export, reconcile any cloud commits first. Never restore stale local state over cloud silently.

## P01 handoff prompt
TRIGGER: implement P01 only in just_ielts_learning. MUST READ all seven P00 documents, pinned current source files in EXISTING_STATE_AUDIT.md, current main diff and official Supabase database/security docs. APPLY: keep corpus unchanged; source/learner separation, event ledger, deterministic SRS, least privilege; surface disagreements instead of changing policy. EXECUTE: produce physical ERD, field types/nullability/check/unique/FK constraints, transaction and security design, versioned event schemas, index/query plan, fixture matrix, migration drafts and rollback plan in an isolated branch. Do not apply remote migrations; no personal data, no secrets. AVOID: direct privileged Tutor SQL, duplicate SRS rules, false acceptance, arbitrary default learner progress. OUTPUT: changed file paths, design rationale, requirement-to-test matrix, local validation output (or blockers), decisions pending. LIMIT: P01 design and local synthetic validation only; no production deployment, no automatic merging or corpus edits.

## P02.1B change history

The revised sequence adds P02.1B and P02.1C and extends P03–P09 for owner-operated distribution. The original P01 and P02 results remain historical evidence. Unrelated policy approvals stay open. See [change impact](p02-1/p02-1b/ARCHITECTURE_CHANGE_IMPACT.md).

## P03.1 policy freeze

P03.1 records the approved policy and revised D06 between P03 and P04. The freeze report identifies the verified P03 baseline and the P04 handoff. Implement the approved scheduled-item transitions in the isolated P04 engine and verify commit and replay against the frozen fixtures. Apply future adapter, consent and lifecycle prerequisites at the gates in the freeze report. [Policy freeze report](p03-1/P03_1_POLICY_FREEZE_REPORT.md) · [P04 fixtures](p03-1/POLICY_ACCEPTANCE_FIXTURES.md)
