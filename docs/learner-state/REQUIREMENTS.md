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
