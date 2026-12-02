# Chat progress adapter

GitHub: read-only corpus + legacy progress. For ChatGPT Web, [session-based-cloud.md](session-based-cloud.md) is authoritative: Supabase holds committed personal state via qualified learner-scoped MCP only. This document's private Project checkpoint steps are an explicit fallback, not cloud persistence. Never read state for ordinary lessons or static schedules.

## READ / RESUME (only personal-state intent)
1. Active task → latest readable private Project checkpoint → permitted legacy [curriculum](../progress/curriculum.json)/[vocabulary journal](../progress/vocabulary.jsonl) when needed. Merge observed items by ID/date.
2. Locate actual records via [sessions](../progress/sessions/) if list/search available; else unfinished_lesson or learner-provided checkpoint. Resolve saved IDs in current indexes.
3. Keep exact unfinished item; distinguish done/partial/no evidence by track; move only active track on evidence or explicit request. Missing dependency → disclose, accept learner-provided material.

## SAVE (consent required)
Use the qualified session-level atomic save when available; a session may have no prior state read. Otherwise the private checkpoint below is pending/not saved to cloud; do not invoke per-answer legacy persistence.
- No actual session → no record. Use [session template](../progress/templates/session.md) as applicable; preserve unrelated evidence/errors/due dates.
- Checkpoint: session ID/time, local date, skill/type, source/ref/path/ID, attempted/completed, unfinished, next step, principles, observed outcomes; entry_key/Level/Stage/next_review_date changes and track position when applicable.
- Exclude full tasks, audio, solutions and identifying data.
- Return checkpoint in chat; state actual location. For cross-chat reuse, learner may choose **Add to project sources**. Claim Project persistence only with evidence; if inaccessible, resume old chat or import supplied checkpoint.

Local storage: [AGENTS.md](../AGENTS.md).
