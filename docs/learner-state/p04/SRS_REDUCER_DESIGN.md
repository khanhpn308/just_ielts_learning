# SRS reducer design

## Dispatch

| Policy | Contract | Reducer | Projection |
| --- | --- | --- | --- |
| `p03-synthetic-v1` | P01 v1 | `p03-project-v1` | Historical P03 projector |
| `learning-policy-v1` | P01 v1 | `p04-srs-v1` | `project_p04` v1 |
| `srs-v1-draft` | P01 draft fixtures | Unavailable | Rejected |

The batch accepts one policy ID. P04 accepts `ITEM_INTRODUCED`, `ITEM_REENCOUNTERED`, and `ITEM_ASSESSED` for operator-verified synthetic vocabulary. The operator uses the existing P03 session lifecycle for those sessions. A mixed owner stream can contain batches from both policies. An approved P04 assessment requires a P04 introduction and an initialized schedule. P03 item events cannot modify P04 item history.

The historical P03 policy supports `SESSION_OPENED`, `SESSION_PAUSED`, `SESSION_RESUMED`, `SESSION_CLOSED`, `TRACK_SELECTED`, `UNIT_PROGRESS_UPDATED`, `TOPIC_PROGRESS_UPDATED`, `ATTEMPT_RECORDED`, `ITEM_INTRODUCED`, `ITEM_REENCOUNTERED`, and `ERROR_OBSERVED`. Both policies reject `ERROR_RETESTED`, `CONSENT_CHANGED`, `LEGACY_BASELINE_IMPORTED`, and `CORRECTION_APPLIED`. The historical P03 policy also rejects `ITEM_ASSESSED`.

Keep the RPC signature. Return the stored policy ID for a committed batch and for its exact retry. The v2 response schema extends the v1 policy discriminator. Ordered v1 receipts retain their event ID, batch ID, revision, sequence, payload hash, and original ingress timestamp. A retry changes the status to `ALREADY_COMMITTED`.

## Authoritative transition

`project_p04` verifies the attestation, active owner session, source, item identity, observation order, known schedule and evidence. It resolves whether there is any previous actual assessment and whether this frozen local date has already counted. It only then calls `p04_reduce` with the validated prior state, outcome, calendar date, history flags and committed revision. The dispatch fixes the policy. The reducer is immutable and uses PostgreSQL date-plus-integer arithmetic. The reducer version contains the approved stage intervals.

Initialize an eligible schedule at L0, Stage 0 and due tomorrow. For assessments, failure and a first actual assessment take precedence. Assistance preserves the stage and may shorten the due date even on a previously counted day. Independent success preserves the schedule on a counted date or before due. Other due independent successes promote one stage, capped at five, then use the resulting stage interval. Only promotion changes the last advancement date.

Every accepted assessment appends one review row and updates observed mastery. Review count advances once per owner, item and frozen date. Lapse count advances once per distinct assessed failure. The owner revision lock serializes membership checks, and a partial unique index on counted history rows enforces the date invariant. Assessment kind records the observed activity. Timing comes from prior history and due date.

## Physical storage

| Relation | P04 usage |
| --- | --- |
| `learning_items`, `item_sources` | Reuse escaped key, display/normalized expression, normalizer ID, POS, sense, kind, meaning, first membership, and source-event links. |
| `vocabulary_state` | Reuse the owner/entry PK, bounded level/stage, outcome, date columns, integer counters, policy FK and committed revision. Introductions without a schedule create no row. |
| `review_history` | Reuse the owner/event PK, item FK, local date, kind, timing, outcome, prior/new mastery, stage and due date, and count flags. Session, source, evidence and policy come from the owner-scoped canonical event FK. |
| `learning_events`, `submission_batches` | Reuse sequence, revision, canonical JSON and source references. Keep frozen UTC instant, zone, offset, and date. |
| `policy_versions`, `learner_profiles` | Register the approved reducer pairing. Continue locking the profile revision. Read the provisioned timezone at ingress. |
| `ielts_p04_private.p04_observations` | Store operator attestation for one exact observation. The owner/observation PK prevents rebinding. The owner/event unique key provides replay lookup. |

[Approved reducer specification](../p03-1/SRS_TRANSITION_SPECIFICATION.md) · [Additive migration](../../../supabase/migrations/20261129111842_p04_srs.sql) · [Response v2](schemas/v2/batch-response.schema.json)
