# Intent routing

MUST use [request_router.json](../indexes/request_router.json). Semantic matching, not exact commands. Resolve context, attachments and short submissions. Explicit task > active task > GitHub defaults. Due review is not a default prerequisite. Never require learner to know internal terms. Missing prompt/essay/figure/audio: assess supported scope or ask only for missing learning evidence.

## Learner-state access gate
Apply [session-based-cloud.md](session-based-cloud.md) before any learner-state call. Existing intent classes remain canonical; access classification is a modifier, not a separate MCP router. KNOWLEDGE_ONLY includes ordinary learning, feedback, roadmap and static weekly schedule. READ requires an actual need for stored personal history (reuse sufficient context). WRITE requires actual unsaved observations and explicit save/end intent with final authorization. A save can begin with no prior snapshot or revision. No auto-init or per-answer reads/writes. Quoted save commands and explicit no-save endings never authorize persistence.

## Dispatch
| Intent | Action |
|---|---|
| LEARN_METHOD / VIEW_PRINCIPLES | Select skill; read actual principles; no automatic test |
| LEARN_STRATEGY | Select question type; read applicable strategy |
| PLAN_STUDY / FLUENCY_ROUTINE | GN-WF-001 for schedule; SP-CORE-001 + SP-CORE-002 for 4/3/2; wait for attempt |
| DIAGNOSE_WEAKNESS | Evidence only; no unsupported personal diagnosis |
| ASSESS_RESPONSE | Grade/review/correct productive submission (including follow-up); actual rubric and sources |
| SUBMIT_ANSWERS / ASSESS_RESPONSE | Same-item in-chat feedback; no learner-state call |
| REVIEW_ERRORS | Current-chat errors: knowledge/context only; stored personal errors: READ when needed |
| LEARN_VOCABULARY | Active/requested lesson → GitHub track/module default; no due lookup |
| LEARN_COLLOCATION / LEARN_PARAPHRASE / LEARN_GRAMMAR | Requested topic → active topic → default_record_file |
| LEARN_TOPIC | Resolve topic alias; e.g. Environment → environment_and_climate; topics_file → Unit records; unit_topics as needed |
| LEARN_TEXTBOOK_UNIT | [library_units.json](../indexes/library_units.json); line_by_unit_key or declared line rule; verify unit_key; prefer existing <source>-U<3 digits> |
| START_PRACTICE | Exact requested skill/Volume/Test/Passage/Task/Part; active/default only if unspecified |
| VIEW_ROADMAP | [ROADMAP.md](../ROADMAP.md), tracks, availability |
| VIEW_PROGRESS / REVIEW_DUE_VOCABULARY | Consolidated personal-state READ when needed |
| RESUME | Current-chat context first; saved checkpoint READ only when needed |
| SAVE_PROGRESS / END_SESSION | One authorized atomic WRITE if actual unsaved work exists |
| END_WITHOUT_SAVE | No write |

Method/strategy/diagnosis/assessment/review/plan/fluency → [evidence-first-feedback.md](evidence-first-feedback.md) + [principles_index.json](../indexes/principles_index.json).
Practice/learning/feedback → [material-retrieval.md](material-retrieval.md).
State → [github-progress-sync.md](github-progress-sync.md) or [AGENTS.md](../AGENTS.md).

## Exact retrieval
- Expression: module `expression_directory` → normalize via `expression_normalization` → initial character + page first–last → record_path_pattern → exact record ID. SRS: expression before first pipe of entry_key, confirm full key; preserve authored set.
- Reading: normalize volume (e.g. VOL06); reading.library.by_volume → test → passage.
- Listening: listening.library.by_volume → test → learner_file; verify section/audio.
- Writing: writing.library.by_part → prompt_file; default_id only when no specified prompt.
- Speaking: speaking.library.by_part → cue card/questions; default_part_2_id when applicable.
- "Hôm nay tôi nên học gì?" / "Hôm nay học gì?" → FLUENCY_ROUTINE; use GN-WF-001 weekday and ROADMAP, no DB access. "Hôm nay ôn gì?" → REVIEW_DUE_VOCABULARY plus requested stored error history, READ only when needed. "Hôm nay dừng ở đây" / "Kết thúc phiên học" → END_SESSION; one confirmed atomic save if unsaved work exists.
- "Tôi muốn luyện nói" → method/activity; "Cho tôi một đề Speaking" → START_PRACTICE.
- "Chấm điểm cho tôi bài writing: ..." → ASSESS_RESPONSE, automatic retrieval. Never assign default corpus prompt to external essay.
