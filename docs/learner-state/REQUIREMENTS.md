# P00 — Requirements

Status: proposed, traceable to ACCEPTANCE_CRITERIA.md. MUST retain current pedagogical constraints from TUTOR.md and rules/pedagogy-and-srs.md.

| ID | MUST requirement | Priority |
|---|---|---|
| FR-01 | Resume exact active session, track, unit/item and unfinished work across devices. Explicit task overrides defaults. | P0 |
| FR-02 | Record each actually introduced vocabulary/collocation/paraphrase item with source, first studied date, and session; distinguish unique new items, re-introductions and assessments. Grammar/pattern practice can use typed learning items without forcing vocabulary SRS on every grammar record. | P0 |
| FR-03 | Query items introduced today, yesterday, date range or specific session. Support multiple same-day sessions without mixing their item sets. | P0 |
| FR-04 | Preserve entry_key convention and independent meaning/POS senses. Merge verified source references, never merge incompatible senses silently. | P0 |
| FR-05 | Keep mastery level, review stage, due date, review/lapse counters and every review outcome. Compute schedule deterministically using versioned policy. | P0 |
| FR-06 | Query oldest due first, default limit 10; disclose overdue count and honor explicit override. Never mark due review as performed merely by listing it. | P0 |
| FR-07 | Record each error occurrence, category, evidence, correction, linked principle, suspected vs verified cause, retest result, next retest date and group signature; do not automatically close on explanation alone. | P0 |
| FR-08 | Track textbook unit, topic and track progression independently; complete only from required practice evidence. No advance in unrelated track. | P0 |
| FR-09 | Track reading/listening attempts at supported scope, original vs repeated material, answer evidence, verified/unverified grading and actual timing if known. Record rubric-level writing/speaking assessment and limits. | P0 |
| FR-10 | Preserve session goal, source identity, attempted scope, observed outcomes, error IDs, next action, unfinished item; support pause/resume and close. | P0 |
| FR-11 | Query daily/weekly/monthly summaries without loading event history; counts have explicit denominators, date bounds and new/review/retest distinction. | P1 |
| FR-12 | Report recurring errors, retention, overdue counts, skill results on unseen material; recommend evidence-based next practice. No fabricated causal diagnosis or official band. | P1 |
| FR-13 | Import explicitly supplied legacy checkpoints and local state with dry-run, validation, dedup, conflict reports, provenance and rollback/recovery procedure. Missing history stays unknown. | P0 |
| FR-14 | Support export, correction by compensating events, owner-authorized privacy deletion and backup/restore drill. | P0 |
| FR-15 | Preserve consent (explicit save default; optional opt-in auto-save, revocable). Never save simulated or hypothetical practice as actual outcomes. | P0 |
| FR-16 | Support user natural-language requests: xem tiến độ, tiếp tục học, ôn từ hôm nay, ôn từ hôm qua, xem lỗi thường gặp, lưu kết quả, kiểm tra đồng bộ. | P0 |

## Nonfunctional requirements
| ID | Target / constraint |
|---|---|
| NFR-01 | Only authenticated owner-scoped business operations; deny anonymous, cross-learner and direct unauthorized table/schema operations. Administrative connector separated. |
| NFR-02 | Atomic event + projection update; idempotency by (learner_id,event_id) and payload hash. Same ID/different payload rejected. Concurrency controlled by revision/locking; no last-write-wins for stale SRS. |
| NFR-03 | Bound tool responses: default 10 due items, ordinary page <= 50, hard maximum 100; return cursor, counts and revision. Summaries aggregate server-side. Proposed targets, subject to P01/P08. |
| NFR-04 | Test workload: 20k items, 100k review events, 10k errors, 2k sessions, synthetic only. Target indexed due/summary queries without sending full history to agent; p95 DB execution under 500 ms for due lookup and 2 s for monthly summary on representative environment (proposed, measure not guarantee). |
| NFR-05 | Track database disk usage and quota against Free plan actual metrics. No audio/PDF storage. Proposed alert thresholds 70%/85%; verify actual overhead. |
| NFR-06 | Backups encrypted/access-controlled; proposed daily or post-study export when feasible, weekly manual export minimum and restore drill before cutover. Set RPO <= 7 days for manual backup or <= 24 h with proven daily backup; RTO <= 4 hours proposed, not guaranteed. |
| NFR-07 | UTC timestamptz + learner-local date and timezone snapshot. Record server receipt time separately from observed activity; same local day computed consistently. Unknown duration, scores or timestamps nullable. |
| NFR-08 | Version contracts, event reducer and SRS policy. Rebuild projections from ordered committed events and explicit imported baseline; verify hashes/counts. |
| NFR-09 | No production migration or live learner seed until owner approval after P01/P02 tests. No secrets in repo/chat. |
| NFR-10 | Offline/degraded mode preserves pending data; retries must not duplicate events; stale offline reviews require reconciliation rather than silent retroactive updates. |

## Decisions requiring implementation confirmation
Standing consent defaults OFF; no broad automatic write granted at P00. Review-count and same-day edge semantics in DATA_CONTRACT.md are proposed clarifications, requiring P01/P04 fixture approval. Retest intervals for non-vocabulary errors are not specified in current corpus; store explicit planned date, do not invent mandatory policy. No confirmed runtime connector yet; P06 is a mandatory gate.

## P02.1B distribution requirements

The owner approved the distribution model. Existing identifiers and wording retain their original meanings. These P0 requirements add deployment, authentication and support coverage.

| ID | MUST requirement |
|---|---|
| FR-17 | Resolve each authorized client account and Project context to the explicitly authenticated installation-local learner. Read the same committed state across clients. Preserve consent, revisions and receipt semantics when writes become available. |
| FR-18 | Discover the versioned bounded MCP operations. Keep client installation, source access and confirmation handling in adapters with shared Tutor rules and business semantics. Report unavailable operations and unsupported account contexts accurately. |
| NFR-11 | Provision and own an independent Supabase project using versioned artifacts. Keep data, credentials, OAuth grants, keys and administration isolated between installations. Central registration, telemetry and maintainer access remain optional only if separately authorized. |
| NFR-12 | For remote MCP require verified issuer, signing key, expiry, subject, intended resource, approved client, live grant or session and operation permission. Enforce ownership and permission at each callable database boundary. |
| NFR-13 | Offer a validated hosted option that can run with the learner computer off, within verified Free-tier constraints where eligible. Report project pauses, client subscription requirements and unsupported transport behavior. |
| NFR-14 | Install from clean checkout and upgrade independently with reproducible version history, key rotation, state-preserving recovery, and owner-controlled backup and restore. |

Trace each new requirement in [P02.1B traceability](p02-1/p02-1b/P02_1B_REQUIREMENTS_TRACEABILITY.md).

## P03.1 approved requirements

The existing identifiers below now have versioned implementation criteria. Keep the original P00 text as historical context.

| Requirements | Approved interpretation |
| --- | --- |
| FR-01, FR-10 | Resume the unique matching active or paused session. Present eligible candidates when ambiguous. Preserve and link a closed session's unfinished checkpoint when opening continuation. |
| FR-02, FR-04, FR-13 | Use the pinned lexical normalizer, stable POS and sense, explicit item kinds and reviewed source reconciliation. Preserve unknown legacy history. |
| FR-05, FR-06, NFR-07, NFR-08 | Apply S01–S15 with deterministic precedence, separate UTC observation and receipt times, and frozen local date, zone and offset. Replay by original policy. |
| FR-07, FR-12 | Retain actual occurrences and supported retests. Independent new context is required for resolution. Reopen an established group on recurrence. |
| FR-08, FR-09 | Require curriculum-specific completion evidence and reconcile exposure across refs. Keep coverage, estimates and unverified grades explicit. |
| FR-14 | Keep ordinary history append-only. Separately authorize and validate compensation and its downstream replay. |
| FR-15, FR-16, FR-18, NFR-02, NFR-10 | Support Manual Save and explicit Session-end Save with standing consent off until opt-in. Bind trusted authorization and client confirmation to exact proposed events. Require verified receipts and preserve interrupted work. |

[Approved policy and scope](p03-1/APPROVED_LEARNING_POLICY_V1.md) · [Event and gate mapping](p03-1/P03_1_POLICY_FREEZE_REPORT.md#policy-reconciliation-and-implementation-map)
