-- P01 draft. Apply only to an authorized synthetic database.
create schema learner_private;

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

create function learner_private.escape_key_part(part text) returns text
  language sql immutable strict set search_path = pg_catalog
  as $$ select replace(replace(part, '%', '%25'), '|', '%7C') $$;

create table learner_private.policy_versions (
  policy_version learner_private.identifier primary key,
  contract_version smallint not null check (contract_version > 0),
  reducer_version learner_private.identifier,
  intervals_days smallint[] not null,
  policy_status text not null check (policy_status in ('draft','approved','retired')),
  unique (policy_version, contract_version),
  check (array_ndims(intervals_days) = 1 and cardinality(intervals_days) = 6
         and array_position(intervals_days, null) is null and 0 < all(intervals_days)),
  check (policy_status = 'draft' or reducer_version is not null)
);
insert into learner_private.policy_versions values
  ('srs-v1-draft', 1, null, array[1,2,3,7,16,30]::smallint[], 'draft');

create table learner_private.learner_profiles (
  learner_id uuid primary key references auth.users(id),
  timezone learner_private.identifier not null,
  target_band numeric(2,1) check (target_band between 0 and 9 and mod(target_band, 0.5) = 0),
  active_track learner_private.identifier,
  save_consent boolean not null default false,
  consent_version bigint not null default 0 check (consent_version >= 0),
  revision bigint not null default 0 check (revision >= 0),
  created_at timestamptz not null default statement_timestamp()
);

create table learner_private.source_refs (
  learner_id uuid not null references learner_private.learner_profiles,
  source_ref_id uuid not null,
  ref_kind text not null check (ref_kind in ('corpus','user_material')),
  repository learner_private.identifier,
  commit_sha text check (commit_sha ~ '^[0-9a-f]{40}$'),
  source_path text check (length(source_path) between 1 and 512 and source_path !~ '(^/|(^|/)\.\.(/|$))'),
  source_id learner_private.identifier,
  unit_key learner_private.identifier,
  item_id learner_private.identifier,
  question_id learner_private.identifier,
  user_material_id learner_private.identifier,
  verification learner_private.verification not null,
  evidence_locator text check (length(evidence_locator) between 1 and 256),
  primary key (learner_id, source_ref_id),
  unique nulls not distinct (learner_id, ref_kind, repository, commit_sha, source_path, source_id,
    unit_key, item_id, question_id, user_material_id, verification, evidence_locator),
  check (octet_length(concat(repository, source_path, source_id, unit_key, item_id,
                            question_id, user_material_id, evidence_locator)) <= 1900),
  check (
    (ref_kind = 'corpus' and repository is not null and commit_sha is not null
      and source_path is not null and source_id is not null and user_material_id is null)
    or (ref_kind = 'user_material' and user_material_id is not null and repository is null
      and commit_sha is null and source_path is null and source_id is null and unit_key is null)
  )
);

create table learner_private.import_batches (
  learner_id uuid not null references learner_private.learner_profiles,
  import_id uuid not null,
  source_fingerprint learner_private.sha256 not null,
  source_kind text not null check (source_kind in ('local','private_checkpoint','authorized_export')),
  manifest jsonb not null check (jsonb_typeof(manifest) = 'object' and octet_length(manifest::text) <= 16384),
  result_counts jsonb check (jsonb_typeof(result_counts) = 'object' and octet_length(result_counts::text) <= 2048),
  conflicts jsonb check (jsonb_typeof(conflicts) = 'array' and octet_length(conflicts::text) <= 16384),
  status text not null check (status in ('previewed','committed','rejected')),
  created_at timestamptz not null default statement_timestamp(),
  primary key (learner_id, import_id),
  unique (learner_id, source_fingerprint)
);

create table learner_private.track_state (
  learner_id uuid not null references learner_private.learner_profiles,
  track_id learner_private.identifier not null,
  current_unit_key learner_private.identifier,
  unfinished_item learner_private.identifier,
  revision bigint not null check (revision > 0),
  primary key (learner_id, track_id)
);
alter table learner_private.learner_profiles add foreign key (learner_id, active_track)
  references learner_private.track_state deferrable initially deferred;

create table learner_private.study_sessions (
  learner_id uuid not null references learner_private.learner_profiles,
  session_id uuid not null,
  legacy_id learner_private.identifier,
  import_id uuid,
  opened_at timestamptz,
  local_date date,
  timezone learner_private.identifier,
  skill learner_private.skill not null,
  activity_type learner_private.identifier,
  source_ref_id uuid,
  track_id learner_private.identifier,
  unit_key learner_private.identifier,
  goal learner_private.note,
  status text not null check (status in ('active','paused','closed','unknown')),
  current_item learner_private.identifier,
  attempted_scope learner_private.note,
  observed_outcomes learner_private.note,
  next_action learner_private.note,
  closed_at timestamptz,
  duration_seconds learner_private.counter,
  environment learner_private.identifier,
  revision bigint not null check (revision > 0),
  primary key (learner_id, session_id),
  unique (learner_id, import_id, legacy_id),
  foreign key (learner_id, import_id) references learner_private.import_batches,
  foreign key (learner_id, source_ref_id) references learner_private.source_refs,
  foreign key (learner_id, track_id) references learner_private.track_state,
  check (import_id is not null or (opened_at is not null and local_date is not null and timezone is not null and status <> 'unknown')),
  check ((closed_at is null or status = 'closed') and (closed_at >= opened_at or opened_at is null or closed_at is null)),
  check (import_id is not null or status <> 'closed' or closed_at is not null),
  check (legacy_id is null or import_id is not null)
);

create table learner_private.learning_items (
  learner_id uuid not null references learner_private.learner_profiles,
  entry_key learner_private.entry_key not null,
  expression text not null check (octet_length(expression) between 1 and 512 and length(btrim(expression)) > 0),
  normalized_expression text not null check (octet_length(normalized_expression) between 1 and 512),
  normalization_version learner_private.identifier not null,
  pos learner_private.identifier not null,
  sense_key learner_private.identifier not null,
  kind learner_private.item_kind not null,
  meaning_vi learner_private.note,
  first_studied_date date,
  first_session_id uuid,
  import_id uuid,
  primary key (learner_id, entry_key),
  foreign key (learner_id, first_session_id) references learner_private.study_sessions,
  foreign key (learner_id, import_id) references learner_private.import_batches,
  check (import_id is not null or (first_studied_date is not null and first_session_id is not null)),
  check (entry_key = learner_private.escape_key_part(normalized_expression) || '|'
     || learner_private.escape_key_part(pos) || '|' || learner_private.escape_key_part(sense_key))
);

create table learner_private.submission_batches (
  learner_id uuid not null references learner_private.learner_profiles,
  batch_id uuid not null,
  event_count smallint not null check (event_count between 1 and 100),
  received_at timestamptz not null default statement_timestamp(),
  primary key (learner_id, batch_id)
);

create table learner_private.learning_events (
  learner_id uuid not null references learner_private.learner_profiles,
  event_id uuid not null,
  batch_id uuid not null,
  batch_position smallint not null check (batch_position between 1 and 100),
  event_type learner_private.event_kind not null,
  contract_version smallint not null check (contract_version = 1),
  policy_version learner_private.identifier not null,
  observed_at timestamptz,
  local_date date,
  timezone learner_private.identifier,
  utc_offset_seconds integer check (utc_offset_seconds between -64800 and 64800),
  received_at timestamptz not null default statement_timestamp(),
  session_id uuid,
  source_ref_id uuid,
  consent_basis learner_private.consent_basis not null,
  consent_version bigint not null check (consent_version >= 0),
  expected_revision bigint not null check (expected_revision >= 0),
  committed_revision bigint not null check (committed_revision > 0),
  commit_sequence bigint not null,
  payload jsonb not null check (jsonb_typeof(payload) = 'object' and octet_length(payload::text) <= 32768),
  payload_hash learner_private.sha256 not null,
  entry_key learner_private.entry_key generated always as (
    case when event_type in ('ITEM_INTRODUCED','ITEM_REENCOUNTERED','ITEM_ASSESSED') then payload->>'entry_key' end
  ) stored,
  import_id uuid,
  correction_of_event_id uuid,
  primary key (learner_id, event_id),
  unique (learner_id, commit_sequence),
  unique (learner_id, batch_id, batch_position),
  foreign key (learner_id, batch_id) references learner_private.submission_batches,
  foreign key (policy_version, contract_version) references learner_private.policy_versions (policy_version, contract_version),
  foreign key (learner_id, session_id) references learner_private.study_sessions deferrable initially deferred,
  foreign key (learner_id, source_ref_id) references learner_private.source_refs,
  foreign key (learner_id, entry_key) references learner_private.learning_items deferrable initially deferred,
  foreign key (learner_id, import_id) references learner_private.import_batches,
  foreign key (learner_id, correction_of_event_id) references learner_private.learning_events,
  check (committed_revision = expected_revision + 1 and commit_sequence = committed_revision),
  check (payload_hash = sha256(convert_to(payload::text, 'UTF8'))),
  check ((observed_at is not null and local_date is not null and timezone is not null and utc_offset_seconds is not null)
      or (event_type = 'LEGACY_BASELINE_IMPORTED' and observed_at is null and utc_offset_seconds is null)),
  check (observed_at is null or local_date = ((observed_at at time zone 'UTC') + utc_offset_seconds * interval '1 second')::date),
  check (event_type not in ('SESSION_OPENED','SESSION_PAUSED','SESSION_RESUMED','SESSION_CLOSED',
          'ITEM_INTRODUCED','ITEM_REENCOUNTERED','ITEM_ASSESSED','ERROR_OBSERVED','ERROR_RETESTED','ATTEMPT_RECORDED')
      or session_id is not null),
  check (event_type not in ('ITEM_INTRODUCED','ITEM_REENCOUNTERED','ITEM_ASSESSED','ATTEMPT_RECORDED',
          'UNIT_PROGRESS_UPDATED','TOPIC_PROGRESS_UPDATED') or source_ref_id is not null),
  check ((event_type = 'LEGACY_BASELINE_IMPORTED') = (import_id is not null)),
  check ((event_type = 'LEGACY_BASELINE_IMPORTED') = (consent_basis = 'operator_import')),
  check ((event_type = 'CONSENT_CHANGED') = (consent_basis = 'consent_change')),
  check ((event_type = 'CORRECTION_APPLIED') = (correction_of_event_id is not null)),
  check (correction_of_event_id is distinct from event_id),
  check (event_type <> 'ITEM_ASSESSED' or (
    payload->>'outcome' in ('failed','assisted','recalled','productive')
    and (payload->>'outcome' <> 'assisted' or payload->>'assistance' <> 'none')
    and (payload->>'outcome' not in ('recalled','productive') or payload->>'assistance' = 'none')
    and (payload->>'outcome' <> 'productive' or payload->'new_context' = 'true'::jsonb)
  ))
);

create table learner_private.item_sources (
  learner_id uuid not null references learner_private.learner_profiles,
  entry_key learner_private.entry_key not null,
  source_ref_id uuid not null,
  event_id uuid not null,
  evidence_type learner_private.identifier not null,
  primary key (learner_id, entry_key, source_ref_id),
  foreign key (learner_id, entry_key) references learner_private.learning_items,
  foreign key (learner_id, source_ref_id) references learner_private.source_refs,
  foreign key (learner_id, event_id) references learner_private.learning_events
);

create table learner_private.vocabulary_state (
  learner_id uuid not null references learner_private.learner_profiles,
  entry_key learner_private.entry_key not null,
  level learner_private.mastery,
  review_stage learner_private.stage,
  last_outcome learner_private.outcome,
  last_review_date date,
  next_review_date date,
  review_count learner_private.counter,
  lapse_count learner_private.counter,
  last_advanced_date date,
  policy_version learner_private.identifier not null references learner_private.policy_versions,
  revision bigint not null check (revision > 0),
  primary key (learner_id, entry_key),
  foreign key (learner_id, entry_key) references learner_private.learning_items,
  check (review_count is null or review_count > 0 or last_review_date is null),
  check (last_outcome is null or level is null or
    level = case last_outcome when 'not_assessed' then 0 when 'failed' then 0
                              when 'assisted' then 1 when 'recalled' then 2 when 'productive' then 3 end)
);

create table learner_private.review_history (
  learner_id uuid not null references learner_private.learner_profiles,
  event_id uuid not null,
  entry_key learner_private.entry_key not null,
  local_date date not null,
  assessment_kind text not null check (assessment_kind in ('first_assessment','review','retest','productive_use')),
  timing text not null check (timing in ('initial','early','due','same_day','unscheduled')),
  outcome learner_private.outcome not null check (outcome <> 'not_assessed'),
  previous_level learner_private.mastery,
  new_level learner_private.mastery not null,
  previous_stage learner_private.stage,
  new_stage learner_private.stage,
  previous_due date,
  new_due date,
  counted_review boolean not null,
  counted_lapse boolean not null,
  primary key (learner_id, event_id),
  foreign key (learner_id, event_id) references learner_private.learning_events,
  foreign key (learner_id, entry_key) references learner_private.learning_items,
  check (new_level = case outcome when 'failed' then 0 when 'assisted' then 1
                                 when 'recalled' then 2 when 'productive' then 3 end),
  check (not counted_lapse or outcome = 'failed'),
  check (timing <> 'same_day' or not counted_review)
);

create table learner_private.practice_attempts (
  learner_id uuid not null references learner_private.learner_profiles,
  attempt_id uuid not null,
  event_id uuid not null,
  session_id uuid,
  source_ref_id uuid,
  skill learner_private.skill not null check (skill in ('reading','listening','writing','speaking')),
  scope learner_private.identifier,
  attempt_type text check (attempt_type in ('unseen','repeat','transfer','strategy')),
  observed_at timestamptz,
  local_date date,
  duration_seconds learner_private.counter,
  evidence_medium text check (evidence_medium in ('text','audio','mixed')),
  assessment_status learner_private.assessment_status not null,
  correct learner_private.counter,
  total learner_private.counter,
  rubric_scores jsonb check (jsonb_typeof(rubric_scores) = 'object' and octet_length(rubric_scores::text) <= 4096),
  assessment_limits learner_private.note,
  primary key (learner_id, attempt_id),
  unique (learner_id, event_id),
  unique (learner_id, attempt_id, session_id),
  foreign key (learner_id, event_id) references learner_private.learning_events,
  foreign key (learner_id, session_id) references learner_private.study_sessions,
  foreign key (learner_id, source_ref_id) references learner_private.source_refs,
  check ((correct is null and total is null) or
    (correct is not null and total is not null and correct <= total and total > 0
      and assessment_status = 'verified' and skill in ('reading','listening')
      and (skill <> 'listening' or coalesce(evidence_medium in ('audio','mixed'), false)))),
  check (rubric_scores is null or skill in ('writing','speaking')),
  check (skill <> 'speaking' or coalesce(evidence_medium in ('audio','mixed'), false)
         or not coalesce(rubric_scores ?| array['pronunciation','acoustic_fluency','overall','speed','pauses'], false))
);

create table learner_private.attempt_items (
  learner_id uuid not null references learner_private.learner_profiles,
  attempt_id uuid not null,
  item_id learner_private.identifier not null,
  response_excerpt learner_private.note,
  outcome text check (outcome in ('correct','incorrect','partial','observed','unassessed')),
  verification learner_private.verification not null,
  primary key (learner_id, attempt_id, item_id),
  foreign key (learner_id, attempt_id) references learner_private.practice_attempts,
  check (outcome is null or outcome not in ('correct','incorrect') or verification = 'verified')
);

create table learner_private.error_groups (
  learner_id uuid not null references learner_private.learner_profiles,
  group_id uuid not null,
  error_signature learner_private.identifier not null,
  signature_version learner_private.identifier not null,
  skill learner_private.skill not null,
  category learner_private.identifier not null,
  question_type learner_private.identifier,
  status text not null check (status in ('open','retest_due','resolved','unknown')),
  last_seen date,
  retest_due date,
  next_action learner_private.note,
  primary key (learner_id, group_id),
  unique (learner_id, signature_version, error_signature)
);

create table learner_private.error_occurrences (
  learner_id uuid not null references learner_private.learner_profiles,
  error_id uuid not null,
  event_id uuid not null,
  group_id uuid not null,
  session_id uuid,
  attempt_id uuid,
  attempt_item_id learner_private.identifier,
  local_date date,
  original_answer learner_private.note,
  verified_correction learner_private.note,
  observed_evidence learner_private.note,
  suspected_cause learner_private.note,
  verified_cause learner_private.note,
  cause_evidence learner_private.note,
  principle_ids learner_private.identifier[] check (cardinality(principle_ids) <= 12 and array_position(principle_ids, null) is null),
  correction_procedure learner_private.note,
  import_id uuid,
  legacy_id learner_private.identifier,
  primary key (learner_id, error_id),
  unique (learner_id, event_id),
  unique (learner_id, import_id, legacy_id),
  foreign key (learner_id, event_id) references learner_private.learning_events,
  foreign key (learner_id, group_id) references learner_private.error_groups,
  foreign key (learner_id, session_id) references learner_private.study_sessions,
  foreign key (learner_id, attempt_id) references learner_private.practice_attempts,
  foreign key (learner_id, attempt_id, session_id) references learner_private.practice_attempts (learner_id, attempt_id, session_id),
  foreign key (learner_id, attempt_id, attempt_item_id) references learner_private.attempt_items,
  foreign key (learner_id, import_id) references learner_private.import_batches,
  check (attempt_item_id is null or attempt_id is not null),
  check ((import_id is not null or (session_id is not null and observed_evidence is not null))
    and (attempt_id is null or session_id is not null or import_id is not null)),
  check (legacy_id is null or import_id is not null),
  check ((verified_correction is null or observed_evidence is not null)
    and (verified_cause is null or cause_evidence is not null))
);

create table learner_private.error_retests (
  learner_id uuid not null references learner_private.learner_profiles,
  event_id uuid not null,
  group_id uuid not null,
  session_id uuid,
  local_date date,
  result text check (result in ('passed','failed','assisted','inconclusive')),
  independent boolean,
  new_context boolean,
  evidence learner_private.note,
  next_action learner_private.note,
  primary key (learner_id, event_id),
  foreign key (learner_id, event_id) references learner_private.learning_events,
  foreign key (learner_id, group_id) references learner_private.error_groups,
  foreign key (learner_id, session_id) references learner_private.study_sessions
);

create table learner_private.unit_progress (
  learner_id uuid not null references learner_private.learner_profiles,
  track_id learner_private.identifier not null,
  unit_key learner_private.identifier not null,
  event_id uuid not null,
  status learner_private.progress_status not null,
  evidence_item_ids learner_private.identifier[] check (cardinality(evidence_item_ids) <= 100 and array_position(evidence_item_ids, null) is null),
  last_studied_date date,
  next_action learner_private.note,
  primary key (learner_id, track_id, unit_key),
  foreign key (learner_id, track_id) references learner_private.track_state,
  foreign key (learner_id, event_id) references learner_private.learning_events,
  check (status <> 'completed' or coalesce(cardinality(evidence_item_ids), 0) > 0)
);

create table learner_private.topic_progress (
  learner_id uuid not null references learner_private.learner_profiles,
  topic_id learner_private.identifier not null,
  event_id uuid not null,
  status learner_private.progress_status not null,
  last_studied_date date,
  next_action learner_private.note,
  primary key (learner_id, topic_id),
  foreign key (learner_id, event_id) references learner_private.learning_events
);

create index sessions_resume_idx on learner_private.study_sessions (learner_id, revision desc, session_id)
  where status in ('active','paused');
create index sessions_date_idx on learner_private.study_sessions (learner_id, local_date, session_id);
create index items_first_date_idx on learner_private.learning_items (learner_id, first_studied_date, entry_key)
  where first_studied_date is not null;
create index items_first_session_idx on learner_private.learning_items (learner_id, first_session_id, first_studied_date, entry_key)
  where first_session_id is not null;
create index events_daily_idx on learner_private.learning_events (learner_id, local_date, event_type, commit_sequence);
create index events_session_idx on learner_private.learning_events (learner_id, session_id, commit_sequence)
  where session_id is not null;
create unique index events_one_introduction_idx on learner_private.learning_events (learner_id, entry_key)
  where event_type = 'ITEM_INTRODUCED';
create index vocabulary_due_idx on learner_private.vocabulary_state (learner_id, next_review_date, entry_key)
  where next_review_date is not null;
create index review_failures_idx on learner_private.review_history (learner_id, local_date, entry_key)
  where outcome = 'failed';
create index review_item_idx on learner_private.review_history (learner_id, entry_key, local_date desc, event_id);
create index reviews_daily_idx on learner_private.review_history (learner_id, local_date, event_id);
create index error_occurrences_date_idx on learner_private.error_occurrences (learner_id, local_date, group_id);
create index error_group_history_idx on learner_private.error_occurrences (learner_id, group_id, local_date desc, error_id);
create index error_retest_history_idx on learner_private.error_retests (learner_id, group_id, local_date desc, event_id);
create index error_retests_date_idx on learner_private.error_retests (learner_id, local_date, event_id)
  where result is not null;
create index errors_unresolved_idx on learner_private.error_groups (learner_id, retest_due, group_id)
  where status in ('open','retest_due','unknown');
create index attempts_skill_date_idx on learner_private.practice_attempts (learner_id, skill, local_date desc nulls last, attempt_id);
create index attempts_date_idx on learner_private.practice_attempts (learner_id, local_date desc nulls last, attempt_id);

-- Database guard for root payload shapes in schemas/v1/payloads.schema.json.
create function learner_private.valid_payload_v1(kind learner_private.event_kind, payload jsonb)
returns boolean language sql immutable strict set search_path = pg_catalog as $$
  select case kind
    when 'SESSION_OPENED' then
      jsonb_typeof(payload) = 'object'
      and payload ?& array['skill','activity_type','environment']::text[]
      and payload - array['skill','activity_type','track_id','unit_key','goal','environment','current_item','attempted_scope','observed_outcomes','next_action','duration_seconds']::text[] = '{}'::jsonb
      and (not payload ? 'skill' or jsonb_typeof(payload->'skill') = 'string')
      and (not payload ? 'activity_type' or jsonb_typeof(payload->'activity_type') = 'string')
      and (not payload ? 'track_id' or jsonb_typeof(payload->'track_id') = 'string')
      and (not payload ? 'unit_key' or jsonb_typeof(payload->'unit_key') = 'string')
      and (not payload ? 'goal' or jsonb_typeof(payload->'goal') = 'string')
      and (not payload ? 'environment' or jsonb_typeof(payload->'environment') = 'string')
      and (not payload ? 'current_item' or jsonb_typeof(payload->'current_item') in ('string', 'null'))
      and (not payload ? 'attempted_scope' or jsonb_typeof(payload->'attempted_scope') in ('string', 'null'))
      and (not payload ? 'observed_outcomes' or jsonb_typeof(payload->'observed_outcomes') in ('string', 'null'))
      and (not payload ? 'next_action' or jsonb_typeof(payload->'next_action') in ('string', 'null'))
      and (not payload ? 'duration_seconds' or jsonb_typeof(payload->'duration_seconds') in ('number', 'null'))
    when 'SESSION_PAUSED' then
      jsonb_typeof(payload) = 'object'
      and payload ?& array['current_item']::text[]
      and payload - array['current_item','attempted_scope','observed_outcomes','next_action','duration_seconds']::text[] = '{}'::jsonb
      and (not payload ? 'current_item' or jsonb_typeof(payload->'current_item') in ('string', 'null'))
      and (not payload ? 'attempted_scope' or jsonb_typeof(payload->'attempted_scope') in ('string', 'null'))
      and (not payload ? 'observed_outcomes' or jsonb_typeof(payload->'observed_outcomes') in ('string', 'null'))
      and (not payload ? 'next_action' or jsonb_typeof(payload->'next_action') in ('string', 'null'))
      and (not payload ? 'duration_seconds' or jsonb_typeof(payload->'duration_seconds') in ('number', 'null'))
    when 'SESSION_RESUMED' then
      jsonb_typeof(payload) = 'object'
      and payload - array[]::text[] = '{}'::jsonb
    when 'SESSION_CLOSED' then
      jsonb_typeof(payload) = 'object'
      and payload ?& array['current_item']::text[]
      and payload - array['current_item','attempted_scope','observed_outcomes','next_action','duration_seconds']::text[] = '{}'::jsonb
      and (not payload ? 'current_item' or jsonb_typeof(payload->'current_item') in ('string', 'null'))
      and (not payload ? 'attempted_scope' or jsonb_typeof(payload->'attempted_scope') in ('string', 'null'))
      and (not payload ? 'observed_outcomes' or jsonb_typeof(payload->'observed_outcomes') in ('string', 'null'))
      and (not payload ? 'next_action' or jsonb_typeof(payload->'next_action') in ('string', 'null'))
      and (not payload ? 'duration_seconds' or jsonb_typeof(payload->'duration_seconds') in ('number', 'null'))
    when 'ITEM_INTRODUCED' then
      jsonb_typeof(payload) = 'object'
      and payload ?& array['entry_key','expression','normalized_expression','pos','sense_key','normalization_version','kind','schedule_requested']::text[]
      and payload - array['entry_key','expression','normalized_expression','pos','sense_key','normalization_version','kind','meaning_vi','schedule_requested']::text[] = '{}'::jsonb
      and (not payload ? 'entry_key' or jsonb_typeof(payload->'entry_key') = 'string')
      and (not payload ? 'expression' or jsonb_typeof(payload->'expression') = 'string')
      and (not payload ? 'normalized_expression' or jsonb_typeof(payload->'normalized_expression') = 'string')
      and (not payload ? 'pos' or jsonb_typeof(payload->'pos') = 'string')
      and (not payload ? 'sense_key' or jsonb_typeof(payload->'sense_key') = 'string')
      and (not payload ? 'normalization_version' or jsonb_typeof(payload->'normalization_version') = 'string')
      and (not payload ? 'kind' or jsonb_typeof(payload->'kind') = 'string')
      and (not payload ? 'meaning_vi' or jsonb_typeof(payload->'meaning_vi') in ('string', 'null'))
      and (not payload ? 'schedule_requested' or jsonb_typeof(payload->'schedule_requested') = 'boolean')
    when 'ITEM_REENCOUNTERED' then
      jsonb_typeof(payload) = 'object'
      and payload ?& array['entry_key','evidence_type']::text[]
      and payload - array['entry_key','evidence_type']::text[] = '{}'::jsonb
      and (not payload ? 'entry_key' or jsonb_typeof(payload->'entry_key') = 'string')
      and (not payload ? 'evidence_type' or jsonb_typeof(payload->'evidence_type') = 'string')
    when 'ITEM_ASSESSED' then
      jsonb_typeof(payload) = 'object'
      and payload ?& array['entry_key','assessment_kind','outcome','assistance','new_context','evidence']::text[]
      and payload - array['entry_key','assessment_kind','outcome','assistance','new_context','evidence']::text[] = '{}'::jsonb
      and (not payload ? 'entry_key' or jsonb_typeof(payload->'entry_key') = 'string')
      and (not payload ? 'assessment_kind' or jsonb_typeof(payload->'assessment_kind') = 'string')
      and (not payload ? 'assessment_kind' or (payload->>'assessment_kind') = any(array['first_assessment','review','retest','productive_use']::text[]))
      and (not payload ? 'outcome' or jsonb_typeof(payload->'outcome') = 'string')
      and (not payload ? 'assistance' or jsonb_typeof(payload->'assistance') = 'string')
      and (not payload ? 'assistance' or (payload->>'assistance') = any(array['none','hint','multiple_choice','initial_letter','other']::text[]))
      and (not payload ? 'new_context' or jsonb_typeof(payload->'new_context') = 'boolean')
      and (not payload ? 'evidence' or jsonb_typeof(payload->'evidence') = 'string')
    when 'ERROR_OBSERVED' then
      jsonb_typeof(payload) = 'object'
      and payload ?& array['error_id','group_id','error_signature','signature_version','skill','category','observed_evidence']::text[]
      and payload - array['error_id','group_id','error_signature','signature_version','skill','category','question_type','attempt_id','attempt_item_id','next_action','retest_due','observed_evidence','original_answer','verified_correction','suspected_cause','verified_cause','cause_evidence','principle_ids','correction_procedure']::text[] = '{}'::jsonb
      and (not payload ? 'error_id' or jsonb_typeof(payload->'error_id') = 'string')
      and (not payload ? 'group_id' or jsonb_typeof(payload->'group_id') = 'string')
      and (not payload ? 'error_signature' or jsonb_typeof(payload->'error_signature') = 'string')
      and (not payload ? 'signature_version' or jsonb_typeof(payload->'signature_version') = 'string')
      and (not payload ? 'skill' or jsonb_typeof(payload->'skill') = 'string')
      and (not payload ? 'category' or jsonb_typeof(payload->'category') = 'string')
      and (not payload ? 'question_type' or jsonb_typeof(payload->'question_type') = 'string')
      and (not payload ? 'attempt_id' or jsonb_typeof(payload->'attempt_id') = 'string')
      and (not payload ? 'attempt_item_id' or jsonb_typeof(payload->'attempt_item_id') = 'string')
      and (not payload ? 'next_action' or jsonb_typeof(payload->'next_action') = 'string')
      and (not payload ? 'retest_due' or jsonb_typeof(payload->'retest_due') = 'string')
      and (not payload ? 'observed_evidence' or jsonb_typeof(payload->'observed_evidence') = 'string')
      and (not payload ? 'original_answer' or jsonb_typeof(payload->'original_answer') = 'string')
      and (not payload ? 'verified_correction' or jsonb_typeof(payload->'verified_correction') = 'string')
      and (not payload ? 'suspected_cause' or jsonb_typeof(payload->'suspected_cause') = 'string')
      and (not payload ? 'verified_cause' or jsonb_typeof(payload->'verified_cause') = 'string')
      and (not payload ? 'cause_evidence' or jsonb_typeof(payload->'cause_evidence') = 'string')
      and (not payload ? 'principle_ids' or jsonb_typeof(payload->'principle_ids') = 'array')
      and (not payload ? 'correction_procedure' or jsonb_typeof(payload->'correction_procedure') = 'string')
    when 'ERROR_RETESTED' then
      jsonb_typeof(payload) = 'object'
      and payload ?& array['group_id','result','independent','new_context','evidence']::text[]
      and payload - array['group_id','result','independent','new_context','evidence','next_action','retest_due']::text[] = '{}'::jsonb
      and (not payload ? 'group_id' or jsonb_typeof(payload->'group_id') = 'string')
      and (not payload ? 'result' or jsonb_typeof(payload->'result') = 'string')
      and (not payload ? 'independent' or jsonb_typeof(payload->'independent') = 'boolean')
      and (not payload ? 'new_context' or jsonb_typeof(payload->'new_context') = 'boolean')
      and (not payload ? 'evidence' or jsonb_typeof(payload->'evidence') = 'string')
      and (not payload ? 'next_action' or jsonb_typeof(payload->'next_action') = 'string')
      and (not payload ? 'retest_due' or jsonb_typeof(payload->'retest_due') in ('string', 'null'))
    when 'ATTEMPT_RECORDED' then
      jsonb_typeof(payload) = 'object'
      and payload ?& array['attempt_id','skill','scope','attempt_type','evidence_medium','assessment_status','items']::text[]
      and payload - array['attempt_id','skill','scope','attempt_type','duration_seconds','evidence_medium','assessment_status','correct','total','rubric_scores','assessment_limits','items']::text[] = '{}'::jsonb
      and (not payload ? 'attempt_id' or jsonb_typeof(payload->'attempt_id') = 'string')
      and (not payload ? 'skill' or jsonb_typeof(payload->'skill') = 'string')
      and (not payload ? 'skill' or (payload->>'skill') = any(array['reading','listening','writing','speaking']::text[]))
      and (not payload ? 'scope' or jsonb_typeof(payload->'scope') = 'string')
      and (not payload ? 'attempt_type' or jsonb_typeof(payload->'attempt_type') = 'string')
      and (not payload ? 'attempt_type' or (payload->>'attempt_type') = any(array['unseen','repeat','transfer','strategy']::text[]))
      and (not payload ? 'duration_seconds' or jsonb_typeof(payload->'duration_seconds') in ('number', 'null'))
      and (not payload ? 'evidence_medium' or jsonb_typeof(payload->'evidence_medium') = 'string')
      and (not payload ? 'evidence_medium' or (payload->>'evidence_medium') = any(array['text','audio','mixed']::text[]))
      and (not payload ? 'assessment_status' or jsonb_typeof(payload->'assessment_status') = 'string')
      and (not payload ? 'correct' or jsonb_typeof(payload->'correct') = 'number')
      and (not payload ? 'total' or jsonb_typeof(payload->'total') = 'number')
      and (not payload ? 'rubric_scores' or jsonb_typeof(payload->'rubric_scores') = 'object')
      and (not payload ? 'assessment_limits' or jsonb_typeof(payload->'assessment_limits') = 'string')
      and (not payload ? 'items' or jsonb_typeof(payload->'items') = 'array')
    when 'UNIT_PROGRESS_UPDATED' then
      jsonb_typeof(payload) = 'object'
      and payload ?& array['track_id','unit_key','status']::text[]
      and payload - array['track_id','unit_key','status','evidence_item_ids','next_action','current_unit_key','unfinished_item']::text[] = '{}'::jsonb
      and (not payload ? 'track_id' or jsonb_typeof(payload->'track_id') = 'string')
      and (not payload ? 'unit_key' or jsonb_typeof(payload->'unit_key') = 'string')
      and (not payload ? 'status' or jsonb_typeof(payload->'status') = 'string')
      and (not payload ? 'evidence_item_ids' or jsonb_typeof(payload->'evidence_item_ids') = 'array')
      and (not payload ? 'next_action' or jsonb_typeof(payload->'next_action') = 'string')
      and (not payload ? 'current_unit_key' or jsonb_typeof(payload->'current_unit_key') in ('string', 'null'))
      and (not payload ? 'unfinished_item' or jsonb_typeof(payload->'unfinished_item') in ('string', 'null'))
    when 'TOPIC_PROGRESS_UPDATED' then
      jsonb_typeof(payload) = 'object'
      and payload ?& array['topic_id','status']::text[]
      and payload - array['topic_id','status','next_action','evidence_item_ids']::text[] = '{}'::jsonb
      and (not payload ? 'topic_id' or jsonb_typeof(payload->'topic_id') = 'string')
      and (not payload ? 'status' or jsonb_typeof(payload->'status') = 'string')
      and (not payload ? 'next_action' or jsonb_typeof(payload->'next_action') = 'string')
      and (not payload ? 'evidence_item_ids' or jsonb_typeof(payload->'evidence_item_ids') = 'array')
    when 'TRACK_SELECTED' then
      jsonb_typeof(payload) = 'object'
      and payload ?& array['track_id']::text[]
      and payload - array['track_id']::text[] = '{}'::jsonb
      and (not payload ? 'track_id' or jsonb_typeof(payload->'track_id') = 'string')
    when 'CONSENT_CHANGED' then
      jsonb_typeof(payload) = 'object'
      and payload ?& array['save_consent']::text[]
      and payload - array['save_consent']::text[] = '{}'::jsonb
      and (not payload ? 'save_consent' or jsonb_typeof(payload->'save_consent') = 'boolean')
    when 'LEGACY_BASELINE_IMPORTED' then
      jsonb_typeof(payload) = 'object'
      and payload ?& array['record_kind','record_locator','record_hash','snapshot']::text[]
      and payload - array['record_kind','record_locator','legacy_id','record_hash','snapshot']::text[] = '{}'::jsonb
      and (not payload ? 'record_kind' or jsonb_typeof(payload->'record_kind') = 'string')
      and (not payload ? 'record_kind' or (payload->>'record_kind') = any(array['item','session','track','unit','topic','attempt','error','error_retest']::text[]))
      and (not payload ? 'record_locator' or jsonb_typeof(payload->'record_locator') = 'string')
      and (not payload ? 'legacy_id' or jsonb_typeof(payload->'legacy_id') = 'string')
      and (not payload ? 'record_hash' or jsonb_typeof(payload->'record_hash') = 'string')
      and (not payload ? 'snapshot' or jsonb_typeof(payload->'snapshot') = 'object')
    when 'CORRECTION_APPLIED' then
      jsonb_typeof(payload) = 'object'
      and payload ?& array['reason','action']::text[]
      and payload - array['reason','action','replacement_event_type','replacement']::text[] = '{}'::jsonb
      and (not payload ? 'reason' or jsonb_typeof(payload->'reason') = 'string')
      and (not payload ? 'action' or jsonb_typeof(payload->'action') = 'string')
      and (not payload ? 'action' or (payload->>'action') = any(array['void','replace']::text[]))
      and (not payload ? 'replacement_event_type' or jsonb_typeof(payload->'replacement_event_type') = 'string')
      and (not payload ? 'replacement_event_type' or (payload->>'replacement_event_type') = any(array['ITEM_ASSESSED','ERROR_OBSERVED','ERROR_RETESTED','ATTEMPT_RECORDED','UNIT_PROGRESS_UPDATED','TOPIC_PROGRESS_UPDATED']::text[]))
      and (not payload ? 'replacement' or jsonb_typeof(payload->'replacement') = 'object')
    else false
  end
$$;

alter table learner_private.learning_events add constraint events_payload_v1_check
  check (learner_private.valid_payload_v1(event_type, payload));
