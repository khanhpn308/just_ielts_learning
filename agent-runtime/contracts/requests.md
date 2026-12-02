# GitHub request contract

Create an issue titled `IELTS learning request` in the verified private installation, as the owner. Use one JSON object as the issue body. Omit Markdown fences. Use keys `operation`, `payload`, `approved_digest`. All payloads include `installation_id` from the pinned manifest or the protected installation setting. Generate stable UUIDs once. Never include credentials, full chat logs or unnecessary answers.

| Operation | Additional payload fields |
| --- | --- |
| `start` | session_id, base_revision, purpose |
| `save` | session_id, base_revision, lock_generation, save_id, observations, checkpoint |
| `close_empty` | session_id, base_revision, lock_generation, save_id |
| `due` | as_of, topic, include_early, override_defer, limit, cursor, commit |
| `sync_preview` | None |
| `sync` | upstream_commit, content_head |

Save payload types: session_id and save_id are lowercase UUID strings; base_revision and lock_generation are integers from the pinned active state; observations is an array of 1–500 complete observation objects; `checkpoint` is a nonempty string of at most 1,000 characters, NOT an object. Example: `"checkpoint":"Review the five introduced words next session"`. Introduction-only saves are valid. Verify types and exact allowed enums in the selected evidence contract before approval. Never send `eligibility: ordinary`.

Use null for an unspecified topic, commit or cursor in a due request. Use the returned commit and cursor when continuing. A due query leaves the state branch unchanged.

Compute SHA-256 of the exact payload encoded as UTF-8 with recursively sorted object keys, no spaces between JSON separators and Unicode preserved. Use a deterministic tool. If unavailable, keep the save pending in chat. For a save or empty close obtain explicit learner acceptance of the frozen payload before opening the issue. A payload edit requires fresh acceptance. Use an empty close only when the learner confirms that the session contains zero work.

Read back the worker's issue comment and use its publication commit to verify the receipt and checkpoint on `learning-state`. The receipt path is `progress/receipts/<first two characters of save_id>/<save_id>.json`. Verify through an owner-scoped repo read even when issue publication or comments return an uncertain result. On a repeat request preserve the save and observation IDs and exactly approved payload. Diagnose stale revisions before requesting a new authorization. If a definitive NOT_SAVED has no receipt, preserve session/observation identities, correct invalid fields, use a new save_id for a changed payload, recompute its digest and request fresh approval. Never change the payload of an uncertain or committed save. Read bounded worker diagnostics (observation_index, field, rule, allowed values); do not load engine code during learning.

For error groups or saved occurrences use `errors` with group_id (null lists groups), limit, commit and optional cursor. For a historical drill-down use `report` with as_of, period (daily, weekly, monthly, yearly, all, custom), start, end (exclusive), skill, topic, knowledge_kind and commit. Use null for unspecified filters, dates or commit. Prefer the direct saved overview for ordinary progress.

## Transport and recovery

- No worker for simple exact-path reads. For pending requests inspect the original Issue's worker comments and matching workflow, not a new Issue. Distinguish PENDING_TRIGGER (no matched run/result), RUNNING (matched active run or worker marker without terminal result), FAILED (verified terminal rejection), VERIFIED (terminal successful result; save still requires authoritative receipt). If correlation or publication is uncertain, report PENDING/UNKNOWN, never assume failure or success.
- With explicit retry authorization only, comment on the original owner Issue with exact JSON `{"operation":"retry","approved_digest":"<original 64-character digest>"}`. Do not edit its body. Preserve all IDs and bytes. Do not retry a verified or definitive failed request; corrected payloads require new approval. The worker serializes attempts per Issue and checks prior results, owner, installation and digest. Never send new learning data via a retry comment.
- Do not create request branches during ordinary learning. The read-only branch-trigger probe is a development test, not an approved write transport.
