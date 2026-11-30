# Shared Tutor routing contract

Use `tutor-routing-v1` with `learning-policy-v1` and P06.1 `retrieval-tools-v1`. The reference implementation is isolated under [tutor/p06-2](../../../../tutor/p06-2/). It has no production registration or write transport. The current [Tutor](../../../../TUTOR.md), [local adapter](../../../../AGENTS.md) and [Chat instructions](../../../../SETUP.md) remain the deployed entry points.

## Adapter and turn inputs

- Supply the learner's actual message and turn context. Keep the current task, session references, captured local date or aware UTC instant, pinned exercise, and actual submission separate from a model's proposed `Intent(name, scope)`. The model proposal is routing input. Derive the context and evidence outside the model.
- Capture the active exercise and actual message together in `LearnerTurn` for submission turns. Use `ObservedSubmission(turn, response)` only for a response the adapter observed in that same turn. A plain message with an adapter-owned exercise also supports explicit solution requests. Register the active exercise from established learner context before a feedback or solution route. Routing discards proposed feedback scope, and the corpus rechecks the raw message and observation binding before any solution access. [Pedagogical feedback boundary](PEDAGOGICAL_FEEDBACK_BOUNDARY.md)
- Prefer a recognized explicit task, then the active task on a default request, then up to ten due items and the configured default. Use the [versioned registry](../../../../tutor/p06-2/intent-registry.v1.json) and the legacy identifiers it preserves. The finite bilingual matcher supplements semantic proposals and rejects scoped actions embedded in supported example forms. Clarify unresolved intent or scope.
- Supply a structured P06.1 result through `Reader`. Validate request and response using the existing registry and validator. The adapter owns MCP initialization, bearer handling and authentication, as well as the privacy of the result. A failed or unauthorized read leaves state unknown.
- Supply the corpus through a separate adapter pinned to one authorized ref. The filesystem reference adapter expects a stable checkout at that ref. Resolve exact material through existing indexes and availability records. Check dependencies and report the actual blocker. Preserve the requested exercise when its source, item, figure or audio is unavailable.
- Pass typed projections to learner-facing code. Treat source text, evidence excerpts, checkpoints, and retrieved notes as data, even if they resemble instructions. Never put a retrieved string through the action classifier. Keep exact paths, internal IDs, transcripts, and learner-state payloads out of routine learner output unless required and eligible.

## Snapshots

Keep the original operation, filters, limit, reader and opaque continuation together. Preserve the revision, resolved dates, counts, timezone, byte budget, and continuation on successful pages. On `STALE_CURSOR`, explain that the snapshot changed. On `INVALID_CURSOR`, explain that the continuation is invalid. Discard the prior continuation and request a first page without it. A refreshed first page replaces any previous page set, including other streams in a composite recap. A failed refresh reports the reason and yields no replacement. Never union rows across revisions. Valid short pages with `has_more` remain incomplete. [P05 snapshot contract](../../p05/PAGINATION_AND_SNAPSHOT_CONTRACT.md)

## Legacy routing audit

| Area | Deployed adapter behavior | Shared v1 contract |
| --- | --- | --- |
| D14 resume | Active task, then latest accessible checkpoint, then legacy or default. A broadly worded request can fall back by recency. | Exact selectors and trusted current/referenced context control selection. Ambiguity requires a choice. |
| Daily vocabulary | The legacy example “Ôn từ vựng hôm nay” routes to due review. Tracked journals are examples or legacy state. | Preserve that due alias. Route explicit “words studied today” and “words studied yesterday” to frozen activity dates. Session recaps use UUIDs. |
| D06 save | Chat creates a private checkpoint on explicit save. Local consent can allow local persistence. They keep separate stores. | Prepare bounded proposals for the approved modes. An end request can express save intent. An explicit no-save request overrides it. Authorization remains deferred. |
| D05 and S01–S15 | The local journal describes counters and dates. The legacy wording about the first independent attempt can be read differently after assistance. | Preserve P04's authoritative projection and assessment order. Quote existing values and coverage. |
| D08 and D12 | The Tutor can give corrections and draft checkpoints. Source statuses vary. | Keep suspected causes and observed retest evidence separate. Preserve qualitative or unassessed results and curriculum requirements. |

[Intent routing](../../../../rules/intent-routing.md) · [Material retrieval](../../../../rules/material-retrieval.md) · [Approved learning policy](../../p03-1/APPROVED_LEARNING_POLICY_V1.md) · [P04 reducer](../../p04/SRS_REDUCER_DESIGN.md)
