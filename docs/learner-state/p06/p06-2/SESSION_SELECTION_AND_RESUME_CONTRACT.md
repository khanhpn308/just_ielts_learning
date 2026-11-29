# Session selection and resume

Apply D14. Prefer the requested UUID with its skill and source checks. Use trusted context only when it matches every explicit selector. Use the conversation's exact referenced session for “last session” recaps. The sort order of a candidate list has no authority to identify that reference.

1. For an explicit UUID, read one checkpoint, with skill and source filters if requested. Verify the returned scope. An absent row leaves that exact selector unresolved.
2. For discovery, request a bounded candidate page with the supported predicates. Resume includes active, paused and closed unfinished work. An adapter may supply verified topic bindings by UUID and session revision, since P05 has no session topic column. If topic evidence is missing, report the limitation. Do not infer membership from prose.
3. For multiple matches or a continued candidate list, return a bounded selection with skill, topic if known, checkpoint and available activity dates. Require a learner choice or another scoped page before treating a candidate as unique. Bind any follow-up selection to its exact UUID.
4. Read the exact checkpoint for a unique match. If the candidate and checkpoint revisions disagree, restart discovery. Preserve the current item, next action, provenance, scope and lifecycle. Read detailed activity only when the learner requests it.

| State | Result and handling |
| --- | --- |
| Active | `ACTIVE_CHECKPOINT`. Continue that exact work in the interaction. |
| Paused | `PAUSED_CHECKPOINT`. Expose its saved next step. A lifecycle write requires later approved authorization. |
| Closed with unfinished work | `CLOSED_CONTINUATION_DEFERRED` on resume. Display the preserved checkpoint. A continuation needs a new UUID and linked predecessor revision. |
| Closed without unfinished work | `CLOSED_COMPLETE` on resume. A repeated end request may show the closed checkpoint. |
| Unknown legacy | `UNKNOWN_LEGACY_CHECKPOINT`. Retain the record for reconciliation. |
| No matching persisted session | `NO_MATCHING_SESSION` for a successful exact or scoped read. Backend failure has a separate unavailable outcome. |
| Actual unsaved current session | `CURRENT_UNSAVED` from trusted adapter context. Any future first save needs verified opening evidence and authoritative absence. |

Use the exact selected UUID for session vocabulary. Civil dates belong to activity rows, and do not identify a session. The session checkpoint, candidates, and recap operations are read-only. [Approved D14](../../p03-1/APPROVED_LEARNING_POLICY_V1.md#d14-session-lifecycle) · [Session-end save contract](../../p03-1/SESSION_END_SAVE_CONTRACT.md) · [Operation matrix](INTENT_AND_OPERATION_MATRIX.md)
