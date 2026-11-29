# Physical data dictionary

The catalog listing below was rendered from both P01 migration drafts on PostgreSQL 17.12. Types and unqualified expressions resolve in `learner_private` then `pg_catalog`. `auth.users` belongs to Supabase Auth. See the database design for lifecycle and retention.

All foreign keys use `ON UPDATE NO ACTION` and `ON DELETE NO ACTION`. They are immediate unless marked deferred. No delete cascades into personal data. Ordinary learning writes are append-only for the event ledger and owner-scoped elsewhere. A dash in the default column means there is no default. Nullable columns without defaults store SQL null if omitted. Primary and unique constraints create their supporting indexes.

## Domains and enums

The DDL below records domain bounds and vocabulary. Domain checks permit null. Table-level nullability is shown separately.

```sql
create domain learner_private.identifier as text collate "C"
  check (length(value) between 1 and 128 and btrim(value) = value);
create domain learner_private.note as text
  check (length(value) between 1 and 1000);
create domain learner_private.sha256 as bytea check (octet_length(value) = 32);
create domain learner_private.entry_key as text collate "C"
  check (octet_length(value) <= 1000 and value ~ '^([^|%]|%25|%7C)+[|]([^|%]|%25|%7C)+[|]([^|%]|%25|%7C)+$');
create domain learner_private.mastery as smallint check (value between 0 and 3);
create domain learner_private.stage as smallint check (value between 0 and 5);
create domain learner_private.counter as integer check (value >= 0);
create type learner_private.skill as enum ('vocabulary','grammar','reading','listening','writing','speaking','mixed');
create type learner_private.item_kind as enum ('vocabulary','collocation','paraphrase','pattern');
create type learner_private.outcome as enum ('not_assessed','failed','assisted','recalled','productive');
create type learner_private.event_kind as enum (
  'SESSION_OPENED','SESSION_PAUSED','SESSION_RESUMED','SESSION_CLOSED',
  'ITEM_INTRODUCED','ITEM_REENCOUNTERED','ITEM_ASSESSED','ERROR_OBSERVED','ERROR_RETESTED',
  'ATTEMPT_RECORDED','UNIT_PROGRESS_UPDATED','TOPIC_PROGRESS_UPDATED','TRACK_SELECTED',
  'CONSENT_CHANGED','LEGACY_BASELINE_IMPORTED','CORRECTION_APPLIED'
);
create type learner_private.progress_status as enum ('partial','completed','no_evidence');
create type learner_private.verification as enum ('verified','provisional','disabled','unverified');
create type learner_private.consent_basis as enum ('explicit','standing','consent_change','operator_import');
create type learner_private.assessment_status as enum ('verified','qualitative','unverified','unassessed');
```

## Tables

### `attempt_items`

| Column | PostgreSQL type | Nullable | Default or generation |
| --- | --- | --- | --- |
| `learner_id` | `uuid` | No | — |
| `attempt_id` | `uuid` | No | — |
| `item_id` | `identifier` | No | — |
| `response_excerpt` | `note` | Yes | — |
| `outcome` | `text` | Yes | — |
| `verification` | `verification` | No | — |

```sql
CHECK (((outcome IS NULL) OR (outcome <> ALL (ARRAY['correct'::text, 'incorrect'::text])) OR (verification = 'verified'::verification)));
CHECK ((outcome = ANY (ARRAY['correct'::text, 'incorrect'::text, 'partial'::text, 'observed'::text, 'unassessed'::text])));
FOREIGN KEY (learner_id, attempt_id) REFERENCES practice_attempts(learner_id, attempt_id);
FOREIGN KEY (learner_id) REFERENCES learner_profiles(learner_id);
PRIMARY KEY (learner_id, attempt_id, item_id);
```

### `error_groups`

| Column | PostgreSQL type | Nullable | Default or generation |
| --- | --- | --- | --- |
| `learner_id` | `uuid` | No | — |
| `group_id` | `uuid` | No | — |
| `error_signature` | `identifier` | No | — |
| `signature_version` | `identifier` | No | — |
| `skill` | `skill` | No | — |
| `category` | `identifier` | No | — |
| `question_type` | `identifier` | Yes | — |
| `status` | `text` | No | — |
| `last_seen` | `date` | Yes | — |
| `retest_due` | `date` | Yes | — |
| `next_action` | `note` | Yes | — |

```sql
CHECK ((status = ANY (ARRAY['open'::text, 'retest_due'::text, 'resolved'::text, 'unknown'::text])));
FOREIGN KEY (learner_id) REFERENCES learner_profiles(learner_id);
PRIMARY KEY (learner_id, group_id);
UNIQUE (learner_id, signature_version, error_signature);
CREATE INDEX errors_unresolved_idx ON learner_private.error_groups USING btree (learner_id, retest_due, group_id) WHERE (status = ANY (ARRAY['open'::text, 'retest_due'::text, 'unknown'::text]));
```

### `error_occurrences`

| Column | PostgreSQL type | Nullable | Default or generation |
| --- | --- | --- | --- |
| `learner_id` | `uuid` | No | — |
| `error_id` | `uuid` | No | — |
| `event_id` | `uuid` | No | — |
| `group_id` | `uuid` | No | — |
| `session_id` | `uuid` | Yes | — |
| `attempt_id` | `uuid` | Yes | — |
| `attempt_item_id` | `identifier` | Yes | — |
| `local_date` | `date` | Yes | — |
| `original_answer` | `note` | Yes | — |
| `verified_correction` | `note` | Yes | — |
| `observed_evidence` | `note` | Yes | — |
| `suspected_cause` | `note` | Yes | — |
| `verified_cause` | `note` | Yes | — |
| `cause_evidence` | `note` | Yes | — |
| `principle_ids` | `identifier[]` | Yes | — |
| `correction_procedure` | `note` | Yes | — |
| `import_id` | `uuid` | Yes | — |
| `legacy_id` | `identifier` | Yes | — |

```sql
CHECK (((attempt_item_id IS NULL) OR (attempt_id IS NOT NULL)));
CHECK ((((import_id IS NOT NULL) OR ((session_id IS NOT NULL) AND (observed_evidence IS NOT NULL))) AND ((attempt_id IS NULL) OR (session_id IS NOT NULL) OR (import_id IS NOT NULL))));
CHECK (((legacy_id IS NULL) OR (import_id IS NOT NULL)));
CHECK ((((verified_correction IS NULL) OR (observed_evidence IS NOT NULL)) AND ((verified_cause IS NULL) OR (cause_evidence IS NOT NULL))));
CHECK (((cardinality(principle_ids) <= 12) AND (array_position(principle_ids, (NULL::text)::identifier) IS NULL)));
FOREIGN KEY (learner_id, attempt_id, attempt_item_id) REFERENCES attempt_items(learner_id, attempt_id, item_id);
FOREIGN KEY (learner_id, attempt_id) REFERENCES practice_attempts(learner_id, attempt_id);
FOREIGN KEY (learner_id, attempt_id, session_id) REFERENCES practice_attempts(learner_id, attempt_id, session_id);
FOREIGN KEY (learner_id, event_id) REFERENCES learning_events(learner_id, event_id);
FOREIGN KEY (learner_id) REFERENCES learner_profiles(learner_id);
FOREIGN KEY (learner_id, group_id) REFERENCES error_groups(learner_id, group_id);
FOREIGN KEY (learner_id, import_id) REFERENCES import_batches(learner_id, import_id);
FOREIGN KEY (learner_id, session_id) REFERENCES study_sessions(learner_id, session_id);
PRIMARY KEY (learner_id, error_id);
UNIQUE (learner_id, event_id);
UNIQUE (learner_id, import_id, legacy_id);
CREATE INDEX error_group_history_idx ON learner_private.error_occurrences USING btree (learner_id, group_id, local_date DESC, error_id);
CREATE INDEX error_occurrences_date_idx ON learner_private.error_occurrences USING btree (learner_id, local_date, group_id);
```

### `error_retests`

| Column | PostgreSQL type | Nullable | Default or generation |
| --- | --- | --- | --- |
| `learner_id` | `uuid` | No | — |
| `event_id` | `uuid` | No | — |
| `group_id` | `uuid` | No | — |
| `session_id` | `uuid` | Yes | — |
| `local_date` | `date` | Yes | — |
| `result` | `text` | Yes | — |
| `independent` | `boolean` | Yes | — |
| `new_context` | `boolean` | Yes | — |
| `evidence` | `note` | Yes | — |
| `next_action` | `note` | Yes | — |

```sql
CHECK ((result = ANY (ARRAY['passed'::text, 'failed'::text, 'assisted'::text, 'inconclusive'::text])));
FOREIGN KEY (learner_id, event_id) REFERENCES learning_events(learner_id, event_id);
FOREIGN KEY (learner_id) REFERENCES learner_profiles(learner_id);
FOREIGN KEY (learner_id, group_id) REFERENCES error_groups(learner_id, group_id);
FOREIGN KEY (learner_id, session_id) REFERENCES study_sessions(learner_id, session_id);
PRIMARY KEY (learner_id, event_id);
CREATE INDEX error_retest_history_idx ON learner_private.error_retests USING btree (learner_id, group_id, local_date DESC, event_id);
CREATE INDEX error_retests_date_idx ON learner_private.error_retests USING btree (learner_id, local_date, event_id) WHERE (result IS NOT NULL);
```

### `import_batches`

| Column | PostgreSQL type | Nullable | Default or generation |
| --- | --- | --- | --- |
| `learner_id` | `uuid` | No | — |
| `import_id` | `uuid` | No | — |
| `source_fingerprint` | `sha256` | No | — |
| `source_kind` | `text` | No | — |
| `manifest` | `jsonb` | No | — |
| `result_counts` | `jsonb` | Yes | — |
| `conflicts` | `jsonb` | Yes | — |
| `status` | `text` | No | — |
| `created_at` | `timestamp with time zone` | No | `statement_timestamp()` |

```sql
CHECK (((jsonb_typeof(conflicts) = 'array'::text) AND (octet_length((conflicts)::text) <= 16384)));
CHECK (((jsonb_typeof(manifest) = 'object'::text) AND (octet_length((manifest)::text) <= 16384)));
CHECK (((jsonb_typeof(result_counts) = 'object'::text) AND (octet_length((result_counts)::text) <= 2048)));
CHECK ((source_kind = ANY (ARRAY['local'::text, 'private_checkpoint'::text, 'authorized_export'::text])));
CHECK ((status = ANY (ARRAY['previewed'::text, 'committed'::text, 'rejected'::text])));
FOREIGN KEY (learner_id) REFERENCES learner_profiles(learner_id);
PRIMARY KEY (learner_id, import_id);
UNIQUE (learner_id, source_fingerprint);
```

### `item_sources`

| Column | PostgreSQL type | Nullable | Default or generation |
| --- | --- | --- | --- |
| `learner_id` | `uuid` | No | — |
| `entry_key` | `entry_key` | No | — |
| `source_ref_id` | `uuid` | No | — |
| `event_id` | `uuid` | No | — |
| `evidence_type` | `identifier` | No | — |

```sql
FOREIGN KEY (learner_id, entry_key) REFERENCES learning_items(learner_id, entry_key);
FOREIGN KEY (learner_id, event_id) REFERENCES learning_events(learner_id, event_id);
FOREIGN KEY (learner_id) REFERENCES learner_profiles(learner_id);
FOREIGN KEY (learner_id, source_ref_id) REFERENCES source_refs(learner_id, source_ref_id);
PRIMARY KEY (learner_id, entry_key, source_ref_id);
```

### `learner_profiles`

| Column | PostgreSQL type | Nullable | Default or generation |
| --- | --- | --- | --- |
| `learner_id` | `uuid` | No | — |
| `timezone` | `identifier` | No | — |
| `target_band` | `numeric(2,1)` | Yes | — |
| `active_track` | `identifier` | Yes | — |
| `save_consent` | `boolean` | No | `false` |
| `consent_version` | `bigint` | No | `0` |
| `revision` | `bigint` | No | `0` |
| `created_at` | `timestamp with time zone` | No | `statement_timestamp()` |

```sql
CHECK ((consent_version >= 0));
CHECK ((revision >= 0));
CHECK ((((target_band >= (0)::numeric) AND (target_band <= (9)::numeric)) AND (mod(target_band, 0.5) = (0)::numeric)));
FOREIGN KEY (learner_id, active_track) REFERENCES track_state(learner_id, track_id) DEFERRABLE INITIALLY DEFERRED;
FOREIGN KEY (learner_id) REFERENCES auth.users(id);
PRIMARY KEY (learner_id);
```

### `learning_events`

| Column | PostgreSQL type | Nullable | Default or generation |
| --- | --- | --- | --- |
| `learner_id` | `uuid` | No | — |
| `event_id` | `uuid` | No | — |
| `batch_id` | `uuid` | No | — |
| `batch_position` | `smallint` | No | — |
| `event_type` | `event_kind` | No | — |
| `contract_version` | `smallint` | No | — |
| `policy_version` | `identifier` | No | — |
| `observed_at` | `timestamp with time zone` | Yes | — |
| `local_date` | `date` | Yes | — |
| `timezone` | `identifier` | Yes | — |
| `utc_offset_seconds` | `integer` | Yes | — |
| `received_at` | `timestamp with time zone` | No | `statement_timestamp()` |
| `session_id` | `uuid` | Yes | — |
| `source_ref_id` | `uuid` | Yes | — |
| `consent_basis` | `consent_basis` | No | — |
| `consent_version` | `bigint` | No | — |
| `expected_revision` | `bigint` | No | — |
| `committed_revision` | `bigint` | No | — |
| `commit_sequence` | `bigint` | No | — |
| `payload` | `jsonb` | No | — |
| `payload_hash` | `sha256` | No | — |
| `entry_key` | `entry_key` | Yes | Stored expression `
CASE
    WHEN (event_type = ANY (ARRAY['ITEM_INTRODUCED'::event_kind, 'ITEM_REENCOUNTERED'::event_kind, 'ITEM_ASSESSED'::event_kind])) THEN (payload ->> 'entry_key'::text)
    ELSE NULL::text
END` |
| `import_id` | `uuid` | Yes | — |
| `correction_of_event_id` | `uuid` | Yes | — |

```sql
CHECK (valid_payload_v1(event_type, payload));
CHECK (((batch_position >= 1) AND (batch_position <= 100)));
CHECK (((committed_revision = (expected_revision + 1)) AND (commit_sequence = committed_revision)));
CHECK (((payload_hash)::bytea = sha256(convert_to((payload)::text, 'UTF8'::name))));
CHECK ((correction_of_event_id IS DISTINCT FROM event_id));
CHECK (((event_type <> 'ITEM_ASSESSED'::event_kind) OR (((payload ->> 'outcome'::text) = ANY (ARRAY['failed'::text, 'assisted'::text, 'recalled'::text, 'productive'::text])) AND (((payload ->> 'outcome'::text) <> 'assisted'::text) OR ((payload ->> 'assistance'::text) <> 'none'::text)) AND (((payload ->> 'outcome'::text) <> ALL (ARRAY['recalled'::text, 'productive'::text])) OR ((payload ->> 'assistance'::text) = 'none'::text)) AND (((payload ->> 'outcome'::text) <> 'productive'::text) OR ((payload -> 'new_context'::text) = 'true'::jsonb)))));
CHECK ((((observed_at IS NOT NULL) AND (local_date IS NOT NULL) AND (timezone IS NOT NULL) AND (utc_offset_seconds IS NOT NULL)) OR ((event_type = 'LEGACY_BASELINE_IMPORTED'::event_kind) AND (observed_at IS NULL) AND (utc_offset_seconds IS NULL))));
CHECK (((observed_at IS NULL) OR (local_date = (((observed_at AT TIME ZONE 'UTC'::text) + ((utc_offset_seconds)::double precision * '00:00:01'::interval)))::date)));
CHECK (((event_type <> ALL (ARRAY['SESSION_OPENED'::event_kind, 'SESSION_PAUSED'::event_kind, 'SESSION_RESUMED'::event_kind, 'SESSION_CLOSED'::event_kind, 'ITEM_INTRODUCED'::event_kind, 'ITEM_REENCOUNTERED'::event_kind, 'ITEM_ASSESSED'::event_kind, 'ERROR_OBSERVED'::event_kind, 'ERROR_RETESTED'::event_kind, 'ATTEMPT_RECORDED'::event_kind])) OR (session_id IS NOT NULL)));
CHECK (((event_type <> ALL (ARRAY['ITEM_INTRODUCED'::event_kind, 'ITEM_REENCOUNTERED'::event_kind, 'ITEM_ASSESSED'::event_kind, 'ATTEMPT_RECORDED'::event_kind, 'UNIT_PROGRESS_UPDATED'::event_kind, 'TOPIC_PROGRESS_UPDATED'::event_kind])) OR (source_ref_id IS NOT NULL)));
CHECK (((event_type = 'LEGACY_BASELINE_IMPORTED'::event_kind) = (import_id IS NOT NULL)));
CHECK (((event_type = 'LEGACY_BASELINE_IMPORTED'::event_kind) = (consent_basis = 'operator_import'::consent_basis)));
CHECK (((event_type = 'CONSENT_CHANGED'::event_kind) = (consent_basis = 'consent_change'::consent_basis)));
CHECK (((event_type = 'CORRECTION_APPLIED'::event_kind) = (correction_of_event_id IS NOT NULL)));
CHECK ((committed_revision > 0));
CHECK ((consent_version >= 0));
CHECK ((contract_version = 1));
CHECK ((expected_revision >= 0));
CHECK (((jsonb_typeof(payload) = 'object'::text) AND (octet_length((payload)::text) <= 32768)));
CHECK (((utc_offset_seconds >= '-64800'::integer) AND (utc_offset_seconds <= 64800)));
FOREIGN KEY (learner_id, batch_id) REFERENCES submission_batches(learner_id, batch_id);
FOREIGN KEY (learner_id, correction_of_event_id) REFERENCES learning_events(learner_id, event_id);
FOREIGN KEY (learner_id, entry_key) REFERENCES learning_items(learner_id, entry_key) DEFERRABLE INITIALLY DEFERRED;
FOREIGN KEY (learner_id) REFERENCES learner_profiles(learner_id);
FOREIGN KEY (learner_id, import_id) REFERENCES import_batches(learner_id, import_id);
FOREIGN KEY (learner_id, session_id) REFERENCES study_sessions(learner_id, session_id) DEFERRABLE INITIALLY DEFERRED;
FOREIGN KEY (learner_id, source_ref_id) REFERENCES source_refs(learner_id, source_ref_id);
FOREIGN KEY (policy_version, contract_version) REFERENCES policy_versions(policy_version, contract_version);
PRIMARY KEY (learner_id, event_id);
UNIQUE (learner_id, batch_id, batch_position);
UNIQUE (learner_id, commit_sequence);
CREATE INDEX events_daily_idx ON learner_private.learning_events USING btree (learner_id, local_date, event_type, commit_sequence);
CREATE UNIQUE INDEX events_one_introduction_idx ON learner_private.learning_events USING btree (learner_id, entry_key) WHERE (event_type = 'ITEM_INTRODUCED'::event_kind);
CREATE INDEX events_session_idx ON learner_private.learning_events USING btree (learner_id, session_id, commit_sequence) WHERE (session_id IS NOT NULL);
```

### `learning_items`

| Column | PostgreSQL type | Nullable | Default or generation |
| --- | --- | --- | --- |
| `learner_id` | `uuid` | No | — |
| `entry_key` | `entry_key` | No | — |
| `expression` | `text` | No | — |
| `normalized_expression` | `text` | No | — |
| `normalization_version` | `identifier` | No | — |
| `pos` | `identifier` | No | — |
| `sense_key` | `identifier` | No | — |
| `kind` | `item_kind` | No | — |
| `meaning_vi` | `note` | Yes | — |
| `first_studied_date` | `date` | Yes | — |
| `first_session_id` | `uuid` | Yes | — |
| `import_id` | `uuid` | Yes | — |

```sql
CHECK (((import_id IS NOT NULL) OR ((first_studied_date IS NOT NULL) AND (first_session_id IS NOT NULL))));
CHECK (((entry_key)::text = ((((escape_key_part(normalized_expression) || '|'::text) || escape_key_part((pos)::text)) || '|'::text) || escape_key_part((sense_key)::text))));
CHECK ((((octet_length(expression) >= 1) AND (octet_length(expression) <= 512)) AND (length(btrim(expression)) > 0)));
CHECK (((octet_length(normalized_expression) >= 1) AND (octet_length(normalized_expression) <= 512)));
FOREIGN KEY (learner_id, first_session_id) REFERENCES study_sessions(learner_id, session_id);
FOREIGN KEY (learner_id) REFERENCES learner_profiles(learner_id);
FOREIGN KEY (learner_id, import_id) REFERENCES import_batches(learner_id, import_id);
PRIMARY KEY (learner_id, entry_key);
CREATE INDEX items_first_date_idx ON learner_private.learning_items USING btree (learner_id, first_studied_date, entry_key) WHERE (first_studied_date IS NOT NULL);
CREATE INDEX items_first_session_idx ON learner_private.learning_items USING btree (learner_id, first_session_id, first_studied_date, entry_key) WHERE (first_session_id IS NOT NULL);
```

### `policy_versions`

| Column | PostgreSQL type | Nullable | Default or generation |
| --- | --- | --- | --- |
| `policy_version` | `identifier` | No | — |
| `contract_version` | `smallint` | No | — |
| `reducer_version` | `identifier` | Yes | — |
| `intervals_days` | `smallint[]` | No | — |
| `policy_status` | `text` | No | — |

```sql
CHECK (((policy_status = 'draft'::text) OR (reducer_version IS NOT NULL)));
CHECK ((contract_version > 0));
CHECK (((array_ndims(intervals_days) = 1) AND (cardinality(intervals_days) = 6) AND (array_position(intervals_days, NULL::smallint) IS NULL) AND (0 < ALL (intervals_days))));
CHECK ((policy_status = ANY (ARRAY['draft'::text, 'approved'::text, 'retired'::text])));
PRIMARY KEY (policy_version);
UNIQUE (policy_version, contract_version);
```

### `practice_attempts`

| Column | PostgreSQL type | Nullable | Default or generation |
| --- | --- | --- | --- |
| `learner_id` | `uuid` | No | — |
| `attempt_id` | `uuid` | No | — |
| `event_id` | `uuid` | No | — |
| `session_id` | `uuid` | Yes | — |
| `source_ref_id` | `uuid` | Yes | — |
| `skill` | `skill` | No | — |
| `scope` | `identifier` | Yes | — |
| `attempt_type` | `text` | Yes | — |
| `observed_at` | `timestamp with time zone` | Yes | — |
| `local_date` | `date` | Yes | — |
| `duration_seconds` | `counter` | Yes | — |
| `evidence_medium` | `text` | Yes | — |
| `assessment_status` | `assessment_status` | No | — |
| `correct` | `counter` | Yes | — |
| `total` | `counter` | Yes | — |
| `rubric_scores` | `jsonb` | Yes | — |
| `assessment_limits` | `note` | Yes | — |

```sql
CHECK ((attempt_type = ANY (ARRAY['unseen'::text, 'repeat'::text, 'transfer'::text, 'strategy'::text])));
CHECK ((((correct IS NULL) AND (total IS NULL)) OR ((correct IS NOT NULL) AND (total IS NOT NULL) AND ((correct)::integer <= (total)::integer) AND ((total)::integer > 0) AND (assessment_status = 'verified'::assessment_status) AND (skill = ANY (ARRAY['reading'::skill, 'listening'::skill])) AND ((skill <> 'listening'::skill) OR COALESCE((evidence_medium = ANY (ARRAY['audio'::text, 'mixed'::text])), false)))));
CHECK (((rubric_scores IS NULL) OR (skill = ANY (ARRAY['writing'::skill, 'speaking'::skill]))));
CHECK (((skill <> 'speaking'::skill) OR COALESCE((evidence_medium = ANY (ARRAY['audio'::text, 'mixed'::text])), false) OR (NOT COALESCE((rubric_scores ?| ARRAY['pronunciation'::text, 'acoustic_fluency'::text, 'overall'::text, 'speed'::text, 'pauses'::text]), false))));
CHECK ((evidence_medium = ANY (ARRAY['text'::text, 'audio'::text, 'mixed'::text])));
CHECK (((jsonb_typeof(rubric_scores) = 'object'::text) AND (octet_length((rubric_scores)::text) <= 4096)));
CHECK ((skill = ANY (ARRAY['reading'::skill, 'listening'::skill, 'writing'::skill, 'speaking'::skill])));
FOREIGN KEY (learner_id, event_id) REFERENCES learning_events(learner_id, event_id);
FOREIGN KEY (learner_id) REFERENCES learner_profiles(learner_id);
FOREIGN KEY (learner_id, session_id) REFERENCES study_sessions(learner_id, session_id);
FOREIGN KEY (learner_id, source_ref_id) REFERENCES source_refs(learner_id, source_ref_id);
PRIMARY KEY (learner_id, attempt_id);
UNIQUE (learner_id, attempt_id, session_id);
UNIQUE (learner_id, event_id);
CREATE INDEX attempts_date_idx ON learner_private.practice_attempts USING btree (learner_id, local_date DESC NULLS LAST, attempt_id);
CREATE INDEX attempts_skill_date_idx ON learner_private.practice_attempts USING btree (learner_id, skill, local_date DESC NULLS LAST, attempt_id);
```

### `review_history`

| Column | PostgreSQL type | Nullable | Default or generation |
| --- | --- | --- | --- |
| `learner_id` | `uuid` | No | — |
| `event_id` | `uuid` | No | — |
| `entry_key` | `entry_key` | No | — |
| `local_date` | `date` | No | — |
| `assessment_kind` | `text` | No | — |
| `timing` | `text` | No | — |
| `outcome` | `outcome` | No | — |
| `previous_level` | `mastery` | Yes | — |
| `new_level` | `mastery` | No | — |
| `previous_stage` | `stage` | Yes | — |
| `new_stage` | `stage` | Yes | — |
| `previous_due` | `date` | Yes | — |
| `new_due` | `date` | Yes | — |
| `counted_review` | `boolean` | No | — |
| `counted_lapse` | `boolean` | No | — |

```sql
CHECK ((assessment_kind = ANY (ARRAY['first_assessment'::text, 'review'::text, 'retest'::text, 'productive_use'::text])));
CHECK (((new_level)::smallint =
CASE outcome
    WHEN 'failed'::outcome THEN 0
    WHEN 'assisted'::outcome THEN 1
    WHEN 'recalled'::outcome THEN 2
    WHEN 'productive'::outcome THEN 3
    ELSE NULL::integer
END));
CHECK (((NOT counted_lapse) OR (outcome = 'failed'::outcome)));
CHECK (((timing <> 'same_day'::text) OR (NOT counted_review)));
CHECK ((outcome <> 'not_assessed'::outcome));
CHECK ((timing = ANY (ARRAY['initial'::text, 'early'::text, 'due'::text, 'same_day'::text, 'unscheduled'::text])));
FOREIGN KEY (learner_id, entry_key) REFERENCES learning_items(learner_id, entry_key);
FOREIGN KEY (learner_id, event_id) REFERENCES learning_events(learner_id, event_id);
FOREIGN KEY (learner_id) REFERENCES learner_profiles(learner_id);
PRIMARY KEY (learner_id, event_id);
CREATE INDEX review_failures_idx ON learner_private.review_history USING btree (learner_id, local_date, entry_key) WHERE (outcome = 'failed'::outcome);
CREATE INDEX review_item_idx ON learner_private.review_history USING btree (learner_id, entry_key, local_date DESC, event_id);
CREATE INDEX reviews_daily_idx ON learner_private.review_history USING btree (learner_id, local_date, event_id);
```

### `source_refs`

| Column | PostgreSQL type | Nullable | Default or generation |
| --- | --- | --- | --- |
| `learner_id` | `uuid` | No | — |
| `source_ref_id` | `uuid` | No | — |
| `ref_kind` | `text` | No | — |
| `repository` | `identifier` | Yes | — |
| `commit_sha` | `text` | Yes | — |
| `source_path` | `text` | Yes | — |
| `source_id` | `identifier` | Yes | — |
| `unit_key` | `identifier` | Yes | — |
| `item_id` | `identifier` | Yes | — |
| `question_id` | `identifier` | Yes | — |
| `user_material_id` | `identifier` | Yes | — |
| `verification` | `verification` | No | — |
| `evidence_locator` | `text` | Yes | — |

```sql
CHECK ((octet_length(concat(repository, source_path, source_id, unit_key, item_id, question_id, user_material_id, evidence_locator)) <= 1900));
CHECK ((((ref_kind = 'corpus'::text) AND (repository IS NOT NULL) AND (commit_sha IS NOT NULL) AND (source_path IS NOT NULL) AND (source_id IS NOT NULL) AND (user_material_id IS NULL)) OR ((ref_kind = 'user_material'::text) AND (user_material_id IS NOT NULL) AND (repository IS NULL) AND (commit_sha IS NULL) AND (source_path IS NULL) AND (source_id IS NULL) AND (unit_key IS NULL))));
CHECK ((commit_sha ~ '^[0-9a-f]{40}$'::text));
CHECK (((length(evidence_locator) >= 1) AND (length(evidence_locator) <= 256)));
CHECK ((ref_kind = ANY (ARRAY['corpus'::text, 'user_material'::text])));
CHECK ((((length(source_path) >= 1) AND (length(source_path) <= 512)) AND (source_path !~ '(^/|(^|/)\.\.(/|$))'::text)));
FOREIGN KEY (learner_id) REFERENCES learner_profiles(learner_id);
PRIMARY KEY (learner_id, source_ref_id);
UNIQUE NULLS NOT DISTINCT (learner_id, ref_kind, repository, commit_sha, source_path, source_id, unit_key, item_id, question_id, user_material_id, verification, evidence_locator);
```

### `study_sessions`

| Column | PostgreSQL type | Nullable | Default or generation |
| --- | --- | --- | --- |
| `learner_id` | `uuid` | No | — |
| `session_id` | `uuid` | No | — |
| `legacy_id` | `identifier` | Yes | — |
| `import_id` | `uuid` | Yes | — |
| `opened_at` | `timestamp with time zone` | Yes | — |
| `local_date` | `date` | Yes | — |
| `timezone` | `identifier` | Yes | — |
| `skill` | `skill` | No | — |
| `activity_type` | `identifier` | Yes | — |
| `source_ref_id` | `uuid` | Yes | — |
| `track_id` | `identifier` | Yes | — |
| `unit_key` | `identifier` | Yes | — |
| `goal` | `note` | Yes | — |
| `status` | `text` | No | — |
| `current_item` | `identifier` | Yes | — |
| `attempted_scope` | `note` | Yes | — |
| `observed_outcomes` | `note` | Yes | — |
| `next_action` | `note` | Yes | — |
| `closed_at` | `timestamp with time zone` | Yes | — |
| `duration_seconds` | `counter` | Yes | — |
| `environment` | `identifier` | Yes | — |
| `revision` | `bigint` | No | — |

```sql
CHECK (((import_id IS NOT NULL) OR ((opened_at IS NOT NULL) AND (local_date IS NOT NULL) AND (timezone IS NOT NULL) AND (status <> 'unknown'::text))));
CHECK ((((closed_at IS NULL) OR (status = 'closed'::text)) AND ((closed_at >= opened_at) OR (opened_at IS NULL) OR (closed_at IS NULL))));
CHECK (((import_id IS NOT NULL) OR (status <> 'closed'::text) OR (closed_at IS NOT NULL)));
CHECK (((legacy_id IS NULL) OR (import_id IS NOT NULL)));
CHECK ((revision > 0));
CHECK ((status = ANY (ARRAY['active'::text, 'paused'::text, 'closed'::text, 'unknown'::text])));
FOREIGN KEY (learner_id) REFERENCES learner_profiles(learner_id);
FOREIGN KEY (learner_id, import_id) REFERENCES import_batches(learner_id, import_id);
FOREIGN KEY (learner_id, source_ref_id) REFERENCES source_refs(learner_id, source_ref_id);
FOREIGN KEY (learner_id, track_id) REFERENCES track_state(learner_id, track_id);
PRIMARY KEY (learner_id, session_id);
UNIQUE (learner_id, import_id, legacy_id);
CREATE INDEX sessions_date_idx ON learner_private.study_sessions USING btree (learner_id, local_date, session_id);
CREATE INDEX sessions_resume_idx ON learner_private.study_sessions USING btree (learner_id, revision DESC, session_id) WHERE (status = ANY (ARRAY['active'::text, 'paused'::text]));
```

### `submission_batches`

| Column | PostgreSQL type | Nullable | Default or generation |
| --- | --- | --- | --- |
| `learner_id` | `uuid` | No | — |
| `batch_id` | `uuid` | No | — |
| `event_count` | `smallint` | No | — |
| `received_at` | `timestamp with time zone` | No | `statement_timestamp()` |

```sql
CHECK (((event_count >= 1) AND (event_count <= 100)));
FOREIGN KEY (learner_id) REFERENCES learner_profiles(learner_id);
PRIMARY KEY (learner_id, batch_id);
```

### `topic_progress`

| Column | PostgreSQL type | Nullable | Default or generation |
| --- | --- | --- | --- |
| `learner_id` | `uuid` | No | — |
| `topic_id` | `identifier` | No | — |
| `event_id` | `uuid` | No | — |
| `status` | `progress_status` | No | — |
| `last_studied_date` | `date` | Yes | — |
| `next_action` | `note` | Yes | — |

```sql
FOREIGN KEY (learner_id, event_id) REFERENCES learning_events(learner_id, event_id);
FOREIGN KEY (learner_id) REFERENCES learner_profiles(learner_id);
PRIMARY KEY (learner_id, topic_id);
```

### `track_state`

| Column | PostgreSQL type | Nullable | Default or generation |
| --- | --- | --- | --- |
| `learner_id` | `uuid` | No | — |
| `track_id` | `identifier` | No | — |
| `current_unit_key` | `identifier` | Yes | — |
| `unfinished_item` | `identifier` | Yes | — |
| `revision` | `bigint` | No | — |

```sql
CHECK ((revision > 0));
FOREIGN KEY (learner_id) REFERENCES learner_profiles(learner_id);
PRIMARY KEY (learner_id, track_id);
```

### `unit_progress`

| Column | PostgreSQL type | Nullable | Default or generation |
| --- | --- | --- | --- |
| `learner_id` | `uuid` | No | — |
| `track_id` | `identifier` | No | — |
| `unit_key` | `identifier` | No | — |
| `event_id` | `uuid` | No | — |
| `status` | `progress_status` | No | — |
| `evidence_item_ids` | `identifier[]` | Yes | — |
| `last_studied_date` | `date` | Yes | — |
| `next_action` | `note` | Yes | — |

```sql
CHECK (((status <> 'completed'::progress_status) OR (COALESCE(cardinality(evidence_item_ids), 0) > 0)));
CHECK (((cardinality(evidence_item_ids) <= 100) AND (array_position(evidence_item_ids, (NULL::text)::identifier) IS NULL)));
FOREIGN KEY (learner_id, event_id) REFERENCES learning_events(learner_id, event_id);
FOREIGN KEY (learner_id) REFERENCES learner_profiles(learner_id);
FOREIGN KEY (learner_id, track_id) REFERENCES track_state(learner_id, track_id);
PRIMARY KEY (learner_id, track_id, unit_key);
```

### `vocabulary_state`

| Column | PostgreSQL type | Nullable | Default or generation |
| --- | --- | --- | --- |
| `learner_id` | `uuid` | No | — |
| `entry_key` | `entry_key` | No | — |
| `level` | `mastery` | Yes | — |
| `review_stage` | `stage` | Yes | — |
| `last_outcome` | `outcome` | Yes | — |
| `last_review_date` | `date` | Yes | — |
| `next_review_date` | `date` | Yes | — |
| `review_count` | `counter` | Yes | — |
| `lapse_count` | `counter` | Yes | — |
| `last_advanced_date` | `date` | Yes | — |
| `policy_version` | `identifier` | No | — |
| `revision` | `bigint` | No | — |

```sql
CHECK (((review_count IS NULL) OR ((review_count)::integer > 0) OR (last_review_date IS NULL)));
CHECK (((last_outcome IS NULL) OR (level IS NULL) OR ((level)::smallint =
CASE last_outcome
    WHEN 'not_assessed'::outcome THEN 0
    WHEN 'failed'::outcome THEN 0
    WHEN 'assisted'::outcome THEN 1
    WHEN 'recalled'::outcome THEN 2
    WHEN 'productive'::outcome THEN 3
    ELSE NULL::integer
END)));
CHECK ((revision > 0));
FOREIGN KEY (learner_id, entry_key) REFERENCES learning_items(learner_id, entry_key);
FOREIGN KEY (learner_id) REFERENCES learner_profiles(learner_id);
FOREIGN KEY (policy_version) REFERENCES policy_versions(policy_version);
PRIMARY KEY (learner_id, entry_key);
CREATE INDEX vocabulary_due_idx ON learner_private.vocabulary_state USING btree (learner_id, next_review_date, entry_key) WHERE (next_review_date IS NOT NULL);
```
