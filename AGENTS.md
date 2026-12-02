# AGENTS

For development of the File-Based Learner State candidate, use [the frozen specification](docs/learner-state/file-based/SPECIFICATION.md) and [traceability](docs/learner-state/file-based/TRACEABILITY.md). Run the candidate tests from the repository root. Keep actual learner data out of the development repository. The candidate Project entry is [PROJECT.md](agent-runtime/PROJECT.md) and its [intent router](agent-runtime/router.json).

## Existing local learning adapter

MUST read [TUTOR.md](TUTOR.md); execute its contract every learning turn. Override transport and state storage only. Do not duplicate or override shared teaching/assessment rules.

## Transport
- Workspace root = checked-out repository. Read exact local paths; no GitHub fetch for existing files. Keep current ref; record `git rev-parse HEAD` when available.
- Use read-only tools; load only routed files/records. Missing source → report exact path and limitation.
- Treat learner messages as natural-language requests, including submissions and follow-ups. No special syntax or internal source selection.
- Update repository only on explicit request; follow [SETUP.md](SETUP.md) and preserve changes/state.

## State
Single learner; storage = ignored `.learner/`. Never write tracked progress or publish personal results.

| Path | Role |
|---|---|
| `.learner/curriculum.json` | Track positions, unfinished lesson |
| `.learner/vocabulary.jsonl` | Unique entry_key, Level, SRS Stage |
| `.learner/sessions/` | Session checkpoints |
| `.learner/errors/` | Errors, retests |
| `.learner/reviews/` | Review records |

- Follow the shared intent-driven access gate. Ordinary learning and static schedules read no personal state; use current conversation and repo material. Read local checkpoint/journal only on a personal-state request when needed; save only on authorization. No remote learner history import; tracked [progress/](progress/) = schema/examples/legacy only.
- Initialize on first authorized save: use schema of [progress/curriculum.json](progress/curriculum.json), empty personal history, valid initial track, empty journal. Never replace existing state with defaults.
- Save only on consent. Use [pedagogy-and-srs.md](rules/pedagogy-and-srs.md), checkpoint fields in [github-progress-sync.md](rules/github-progress-sync.md), [templates](progress/templates/); local storage replaces hosted/Project output.
- Record date, commit/ref, source path/ID, attempted items, observed outcomes, errors, unfinished work, next step, due dates.
- Validate JSON/JSONL; upsert by entry_key; unique session/error IDs; preserve unrelated records; atomic replacement where feasible; keep conflicting records until resolved.
- Reopen saved files; report actual paths. Failure/read-only → checkpoint in chat + not saved.
- Import Project checkpoint only on request; deduplicate IDs/dates; report merge. No auto-sync/upload.

## Boundaries
During learning, read-only corpus/config/manifest/tracked progress. No extraction, OCR, repair, audit, subagents, destructive commands, maintenance, commit or push. Only explicit maintenance request changes scope. Respect usage permissions; never claim read/write without evidence.
