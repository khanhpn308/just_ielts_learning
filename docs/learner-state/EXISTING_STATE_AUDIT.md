# P00 — Existing State Audit

## Method and scope
Inspected repository files via GitHub, then verified their blob identities against pinned commit `185a986e9e32a0f418fba2cec89d9c809d511f5a` (15/15). This is a targeted state architecture review, not a full corpus or independent acceptance audit. No private Project checkpoint or local filesystem was inspected. Do not infer that empty tracked templates mean the learner has never studied.

| File | Observed evidence | Migration impact |
|---|---|---|
| TUTOR.md | Shared routing contract, evidence gates, consent, active/private/legacy resume | Keep teaching contract; add cloud adapter after tests |
| AGENTS.md | .learner/ single-learner files; local only; validate/reopen; no autosync | Preserve and import; outbox/cache only after cutover |
| rules/github-progress-sync.md | Private Project checkpoint, manual Add to project sources, consent | Replace routine cloud path; retain fallback |
| rules/pedagogy-and-srs.md | Level 0–3, stages 0–5, intervals [1,2,3,7,16,30]; same-day limit; required journal fields | Preserve; deterministic reducer with tests |
| rules/intent-routing.md | Explicit task > active task > due/default; state adapter dispatch | Preserve routing and update adapter references |
| indexes/request_router.json | SAVE_PROGRESS destination private_chatgpt_project; legacy journal paths for progress/resume/due | Update only at P06 after validation |
| progress/curriculum.json | schema 1.1.0, PRIMARY_CORE IVU-60-U001; empty completed_units/unit_progress/topic_progress; null unfinished_lesson/last_updated | Default seed, not actual completion |
| progress/vocabulary.jsonl | Empty file | No learner rows to import from tracked file |
| progress/templates/session.md | Date/ID/skill/material/attempt type/duration, goal, results/errors/next action | Map fields and preserve nullable values |
| progress/templates/error.md | Error ID, question/attempt, principles, status, original and verified answer, evidence, suspected cause, correction/retest | Split group state and occurrence history; retain uncertainty |
| progress/templates/weekly-review.md | Actual practice, unseen outcomes, recurring errors, three priorities | Server summaries + learner-facing recommendations |
| ROADMAP.md | Track independence; completion evidence; due/active route | Preserve |
| curriculum/tracks.json | PRIMARY_CORE IVU-60 to IVU-65, 50 units; other book tracks | Do not duplicate curriculum; use stable unit IDs |
| indexes/availability.json | 10,792 vocabulary, 4,464 collocation, 235 paraphrase, 704 grammar, 444 textbook entries; verification limitations | Only learner state; do not upgrade verification status |
| SETUP.md | Agent-directive format; separate chat/local; explicit save | Update after cutover, preserve directive format |

## Database observations
Previous read-only connectivity test: SELECT 1 returned 1; PostgreSQL 17.12; public base table query empty. P00 list_migrations returned empty. P00 role probe returned current_user=postgres, session_user=postgres, rolbypassrls=true, rolsuper=false. These are management-plane observations, not proof of a learner-facing authorized runtime. No write test or schema change.

## Findings
- F01 HIGH: State fragmented across chat/local; no canonical cross-device merge.
- F02 HIGH: Current administrative connection bypasses RLS; MUST NOT use as ordinary learner data plane.
- F03 HIGH: Legacy journal is a state snapshot, not necessarily a complete review event history; cannot reconstruct unobserved events or infer dates/counters.
- F04 MEDIUM: Date-based session/error IDs could collide between devices; use UUIDs with legacy ID mappings.
- F05 MEDIUM: SRS prose leaves edge cases (same-day assisted then independent, initial counter, later lapse) needing explicit fixtures before implementation.
- F06 MEDIUM: No stated centralized backup or recovery; must validate restore before cloud cutover.
- F07 MEDIUM: Router currently points directly at tracked defaults. Cloud read failure must never reset active learner progress to default.
- F08 MEDIUM: Current question/source status varies; no automated grading for prohibited/provisional scopes, no unsupported audio/pronunciation claims. Preserve at event and reporting levels.

## Limitations
Actual .learner/ contents and private checkpoints not inspected; source normalization implementation and full corpus index not audited; no live writes or production configuration verification. Database role check is evidence of privilege, not proof of RLS protections. Official MCP and RLS documentation checked (see SECURITY_MODEL.md); changelog markdown endpoint could not be rendered by web fetch, recheck before implementation.

## P02.1B audit addendum

Keep the original findings tied to the stable main commit. P02.1B reviewed the approved P02 branch and preserved the previously untracked P02.1 artifacts and P00 ZIP. The runtime audit adds no production observations. [Baseline and actual checks](p02-1/p02-1b/P02_1B_IMPLEMENTATION_REPORT.md)
