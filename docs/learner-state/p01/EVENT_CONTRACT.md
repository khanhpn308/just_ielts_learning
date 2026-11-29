# Event contract v1

## Wire formats

Use Draft 2020-12 and resolve all schema IDs locally. `submit.schema.json` defines a batch, `event.schema.json` describes proposed event fields, `committed-event.schema.json` adds server fields, `receipt.schema.json` describes a successful per-event receipt, and `common.schema.json` and `payloads.schema.json` define shared fields and all 16 payloads. Validate with format checking and reject unsupported fields. Standalone use of the shared event fragment requires a wrapper with `unevaluatedProperties: false`, as supplied for batch and committed messages.

| Field | Authority and meaning |
| --- | --- |
| `event_id`, `batch_id` | Generate once per submission intent in the adapter. Preserve UUIDs and batch order for retries. |
| `event_type`, `contract_version` | Exact event discriminator and pinned wire version. V1 supports 16 types. |
| `learner_id` | Server derives from verified Auth identity or authorized import target. Committed envelope only. |
| `session_id`, `source`, `source_ref_id` | Owner-scoped session and immutable resolved reference. Preserve Git repository, exact commit, path, ID, applicable question and evidence locator, or explicit user material ID. |
| `observed_at`, `local_date`, `timezone`, `utc_offset_seconds` | Canonical UTC observation instant, ISO learner date, IANA zone and observed offset. Validate zone and offset under the approved learner timezone state. Unknown legacy observation time and offset remain null. Keep frozen civil date and offset on replay. |
| `received_at` | Database transaction ingress timestamp. Preserve the original on retry. |
| `payload`, `payload_hash` | Strict typed object and database-computed SHA-256 of UTF-8 PostgreSQL 17 `jsonb::text`. Treat the hex digest as a server receipt, with exact JSONB equality and immutable request fields also compared. Verify encoding/version behavior during major upgrades. |
| `expected_revision`, `committed_revision`, `commit_sequence` | Owner-stream optimistic expectation, resulting revision, and replay order. One accepted event increments by one. JSON v1 caps revisions at the JavaScript safe integer maximum. |
| `policy_version` | Approved reducer policy selected for the operation. P01 uses a draft ID for synthetic evidence. |
| `consent_basis`, `consent_version` | Verifiable request authorization and consent revision stamped by the server. |
| `import_id`, `correction_of_event_id` | Type-specific owner-scoped evidence of lineage. |

## Payloads and effects

| Event | Typed input and effect |
| --- | --- |
| `SESSION_OPENED` | Skill, activity type, environment, optional source and checkpoint. Open explicit session UUID. |
| `SESSION_PAUSED` | Checkpoint with current item or explicit null. Preserve attempted scope, outcome summary and next step when known. |
| `SESSION_RESUMED` | Empty object, using session UUID in envelope. Resume its stored checkpoint. |
| `SESSION_CLOSED` | Final checkpoint and optional measured duration. Check outstanding work before closure. |
| `ITEM_INTRODUCED` | Identity components, kind, optional meaning, schedule request, source. Create first membership. |
| `ITEM_REENCOUNTERED` | Existing key plus evidence type and source. Record session encounter or another source. |
| `ITEM_ASSESSED` | Key, assessment kind, outcome, assistance, new-context flag and bounded evidence. A failure can occur during a productive task. Award productive mastery only for independent success in new context. |
| `ERROR_OBSERVED` | Group signature/version, observation UUID, observed evidence, optional attempt/question, suspected or verified cause and support, principle and remedy. |
| `ERROR_RETESTED` | Group, result, independence, new-context flag, evidence, optional due date and action. |
| `ATTEMPT_RECORDED` | Attempt UUID, scope, type, evidence medium, bounded submitted items, supported results and limitations. |
| `UNIT_PROGRESS_UPDATED` | Track, unit, evidence IDs where applicable, explicit status and optional new position/checkpoint. |
| `TOPIC_PROGRESS_UPDATED` | Topic, status, optional evidence IDs and next action. |
| `TRACK_SELECTED` | Exact track ID. Existing track position is retained. An unseen track may have an empty saved position. |
| `CONSENT_CHANGED` | Explicit standing-save setting. Separately authorize the command even while regular writes are disabled. |
| `LEGACY_BASELINE_IMPORTED` | One typed snapshot for an item, session, track, unit, topic, attempt, error or documented retest, with locator, record digest, optional legacy ID and owner-approved import batch. |
| `CORRECTION_APPLIED` | Compensating void or typed replacement for an approved observation class. Preserve original event and disclose its supersession in audit output. |

## Validation layers

PostgreSQL enforces version, shape guard, JSONB size, hash, owner FKs, event and batch uniqueness, entry identity, local date versus frozen offset and selected semantic constraints. The SQL shape guard checks required keys, rejects additional keys and validates top-level JSON types. Apply the full JSON Schemas before invoking the write transaction. In the transaction validate the remaining semantic relationships, allowed source scope, note and request byte budgets, evidence quality, business transitions, unique attempt item IDs, timezone and consent. Schema shape and SQL permissions render no evidence claim by themselves.

Use a ceiling of 100 events and a proposed 256 KiB request cap. Accept UTF-8 JSON, reject duplicate keys, limit nesting and compare persisted canonical data on retries. PostgreSQL independently caps each stored payload at 32 KiB in JSONB text representation. Treat source text and evidence as data.

Status vocabulary for later API work is `COMMITTED`, `ALREADY_COMMITTED`, `CONFLICT`, `REJECTED` and client-side `PENDING`. Return field-level codes and current revision on conflicts without echoing sensitive excerpts. A missing receipt is owner-safe and indistinguishable across other tenants. Error response details and external transport mapping belong to P03/P06. [Transaction design](TRANSACTION_DESIGN.md)
