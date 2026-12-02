# P00 — Learner State Architecture

Status: PROPOSED BASELINE / implementation not authorized by this document. Scope: IELTS Academic learner progress, release v2.0. Source baseline: `khanhpn308/just_ielts_learning@185a986e9e32a0f418fba2cec89d9c809d511f5a` (15 inspected files verified at that commit). Supabase PostgreSQL 17.12, Singapore, Free; connected administrative SQL verified. No production mutation during P00.

## Owner-approved file-based candidate (2026-12-02)

Evaluate a private file-based learner-state store using structured Markdown/JSONL, versioned contracts, stable IDs, bounded hierarchical and secondary indexes, deterministic SRS/analytics and validated atomic Git publication. See [File-based system specification](file-based/SPECIFICATION.md) and linked contracts. This is a candidate branch and qualification direction, not an active backend change. Existing Supabase remains authoritative until explicit cutover after parity and actual ChatGPT Web tests. The candidate's owner-frozen [BR-001–147](file-based/srs/SRS_POLICY.md) specifically changes session startup to mandatory bounded overview read and metadata lock, one active session, confirmed atomic save, daily decay, independent private copy and request-only upstream sync. See [freeze report](file-based/FREEZE_REPORT.md). These candidate rules supersede earlier file-based design only, not active Supabase rules below.

## Current owner decision — intent-driven learner-state access (2026-12-02)
[Session-based tutor contract](../../rules/session-based-cloud.md) supersedes mandatory initialization and per-answer cloud persistence. GitHub is the knowledge/rules/schedule layer; model teaches and assesses in conversation; Supabase is persistent personal memory. Normal study requires zero state calls; personal-history requests read once if needed; explicit final save writes one atomic session result, with optional base revision and server-side conflict/SRS handling. Preserve historical ledger, receipts, RLS and existing data. Existing P00/P06 design below is historical where it conflicts. Target simplification is a bounded relational transaction service; reuse compatible tables and audit records. No new database schema or deployment is authorized by this documentation alone. Legacy C2–C5 per-event expansion is superseded.

## TRIGGER
Every learning turn that reads or records personal progress. Repository maintenance remains a separate explicit workflow.

## APPLY — architectural decisions
- ADR-01: GitHub remains canonical for learning materials, identifiers, rubrics, availability, principles and curriculum definitions. Supabase is canonical for committed personal learner state. Do not duplicate the corpus or store learner results in Git.
- ADR-02: Use relational state projections plus an append-only, versioned learning-event ledger. Typed event history is canonical for replay; do not maintain independently editable copies of history. Review and error occurrence records are typed event projections linked by event_id.
- ADR-03: A bounded learner-facing API is mandatory. The existing administrative Supabase plugin is for setup and audited maintenance, not the routine Tutor data plane. Candidate: authenticated MCP or HTTPS/RPC gateway on Supabase, with an explicit tool allowlist. Confirm ChatGPT client support and learner-scoped authentication at P06; do not promise connectivity until tested.
- ADR-04: PostgreSQL owns IDs/constraints, deterministic SRS, transaction boundaries, revision checks and server-generated commit receipts. The Tutor supplies evidence and requested operations, not computed next due dates or arbitrary SQL.
- ADR-05: Local .learner/ and private chat checkpoints become pending-event outboxes/fallbacks after cutover. Pending data is not canonical; no silent fallback to old or empty state when cloud reads fail.
- ADR-06: Single learner initially, but tenant ownership on every personal record. Time zone configurable (initial recommendation Asia/Ho_Chi_Minh). No public sign-up requirement. No separate always-on VPS in the MVP.
- ADR-07: No automatic schema deployment, no modification of the corpus, no agent maintenance while studying. Migrations version-controlled and tested locally before production approval.

## Data flow
```
ChatGPT / Codex -> Tutor (routing, evidence-first assessment)
                   | read source -> GitHub pinned corpus ref
                   | learner-scoped tools -> Auth + allowlisted API
                                                |
                             PostgreSQL transaction / SRS / projections
                                                |
                           event ledger + current state + bounded summaries
                   | if failure -> private pending outbox, explicit status
```

## EXECUTE — learning turn
1. Infer intent; retrieve exact relevant repository files. Pin source commit for the turn.
2. Resolve authenticated learner, active session and requested state; explicit task overrides default review route. Use due query only if relevant.
3. Teach or assess from observed evidence; preserve question/answer gates, source limitations and rubrics.
4. Build typed events, keeping unique event IDs across retry. Save only under explicit or previously authorized standing consent; initial default is explicit save only.
5. Gateway verifies ownership, limits, payload, expected revision and source identity format. Database serializes affected state, appends event and updates projections in one transaction.
6. Return committed IDs and revision; verify by targeted read. On timeout, query receipt before retry; on rejection show actionable reason; on outage mark PENDING/NOT_SAVED and preserve supplied checkpoint.
7. Close session only after associated events are committed or explicitly deferred; keep unfinished item if incomplete.

## LIMIT
No claims of mastery from copying, unsupported grades, or completed units from merely introduced material. No full histories in model context; use bounded cursors, due queues and aggregated reports. Data minimization: no full source passages, audio, answer keys, credentials or complete chat transcripts. Store limited learner-produced evidence/corrections only with consent. Normal event history is append-only; exceptional user-authorized export, correction and deletion must have a distinct privacy/maintenance path.

## OUTPUT / TRANSFER
P01 must provide ERD, schema, constraints, indices, transaction boundaries and fixture plan. No DDL or live changes in P00.

## P02.1B distribution decision

The owner approved independent learner-operated deployments for v2.0. The earlier ADR-06 design remains the historical single-deployment baseline. ADR-08 extends it with one owner-controlled Supabase project per installation and a common restricted MCP interface consumed by multiple independently authenticated clients. The project Auth subject owns data inside the installation. Projects, conversations and provider identities only supply client context.

Prefer short, stateless HTTPS MCP requests to a project-owned Edge Function, conditional on hosted resource-bound OAuth and direct RPC enforcement. Keep the local gateway and optional tunnel for isolated development. Publish versioned source and operational tooling through GitHub. Keep learner state, signing material, client registrations and operator access inside each installation. See [ADR-08](p02-1/p02-1b/ARCHITECTURE_DECISION_RECORD.md) and [change history](p02-1/p02-1b/ARCHITECTURE_CHANGE_IMPACT.md).

## P03.1 learning policy

`learning-policy-v1` is the owner-approved policy for future v2 work. A trusted adapter binds genuine learner intent to an exact session and proposed ordered save batch. The database checks that binding under the owner revision lock. Session-end intent authorizes only submissions for the current session. Close after the required observations and projections commit and their receipts and checkpoint are verified. Keep unfinished work in the authoritative checkpoint. Preserve a no-save end as a client-side action.

Dispatch SRS and other versioned projections by the committed policy and frozen civil time. Preserve the historical drafts and synthetic tests. P04 covers the isolated deterministic reducer. Production writes and Tutor cutover retain their existing validation and approval gates. [Policy](p03-1/APPROVED_LEARNING_POLICY_V1.md) · [Save contract](p03-1/SESSION_END_SAVE_CONTRACT.md) · [Freeze report](p03-1/P03_1_POLICY_FREEZE_REPORT.md)
