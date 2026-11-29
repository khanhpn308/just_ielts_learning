-- P03 stays inert until an isolated synthetic deployment installs its fixture grants.
create schema ielts_p03_private;
create schema ielts_p03_api;
create role ielts_p03_writer nologin noinherit nobypassrls;
revoke all on schema ielts_p03_private, ielts_p03_api from public, anon, authenticated, service_role;
grant usage on schema ielts_p03_private, learner_private to ielts_p03_writer;
grant execute on function learner_private.valid_payload_v1(learner_private.event_kind, jsonb),
  learner_private.escape_key_part(text) to ielts_p03_writer;

alter table learner_private.submission_batches add column p03_request_events jsonb
  check (p03_request_events is null or
    (jsonb_typeof(p03_request_events) = 'array' and jsonb_array_length(p03_request_events) = event_count));
create index p03_item_event_idx on learner_private.learning_events (learner_id, entry_key, commit_sequence desc)
  where entry_key is not null;

create table ielts_p03_private.synthetic_deployment (
  singleton boolean primary key default true check (singleton),
  issuer text not null
);
create table ielts_p03_private.synthetic_permissions (
  learner_id uuid primary key references learner_private.learner_profiles,
  can_write boolean not null default false,
  can_read_receipts boolean not null default false
);
create table ielts_p03_private.synthetic_save_intents (
  learner_id uuid not null references learner_private.learner_profiles,
  batch_id uuid not null,
  approved_events jsonb not null check (jsonb_typeof(approved_events) = 'array'
    and jsonb_array_length(approved_events) between 1 and 100),
  consent_version bigint not null check (consent_version >= 0),
  expires_at timestamptz not null,
  revoked boolean not null default false,
  primary key (learner_id, batch_id)
);
create table ielts_p03_private.synthetic_source_scopes (
  learner_id uuid not null,
  source_ref_id uuid not null,
  track_id learner_private.identifier,
  unit_key learner_private.identifier,
  topic_id learner_private.identifier,
  practice_scope learner_private.identifier not null,
  required_item_ids learner_private.identifier[] not null check (cardinality(required_item_ids) between 1 and 100),
  primary key (learner_id, source_ref_id),
  foreign key (learner_id, source_ref_id) references learner_private.source_refs
);
revoke all on all tables in schema ielts_p03_private from public, anon, authenticated, service_role;
grant select on all tables in schema ielts_p03_private to ielts_p03_writer;
grant select on learner_private.policy_versions to ielts_p03_writer;

-- The writer has no login, membership in broader worker roles, or ledger mutation grant.
do $$
declare rel text;
begin
  foreach rel in array array['learner_profiles','source_refs','submission_batches','learning_events',
    'study_sessions','track_state','unit_progress','topic_progress','learning_items','item_sources',
    'practice_attempts','attempt_items','error_groups','error_occurrences']
  loop
    execute format('grant select on learner_private.%I to ielts_p03_writer', rel);
    execute format('create policy p03_owner_read on learner_private.%I for select to ielts_p03_writer
      using (learner_id = (select auth.uid()))', rel);
  end loop;
  foreach rel in array array['synthetic_permissions','synthetic_save_intents','synthetic_source_scopes']
  loop
    execute format('alter table ielts_p03_private.%I enable row level security', rel);
    execute format('alter table ielts_p03_private.%I force row level security', rel);
    execute format('create policy p03_owner_read on ielts_p03_private.%I for select to ielts_p03_writer
      using (learner_id = (select auth.uid()))', rel);
  end loop;
  foreach rel in array array['submission_batches','learning_events','study_sessions','track_state',
    'unit_progress','topic_progress','learning_items','item_sources','practice_attempts','attempt_items',
    'error_groups','error_occurrences']
  loop
    execute format('grant insert on learner_private.%I to ielts_p03_writer', rel);
    execute format('create policy p03_owner_insert on learner_private.%I for insert to ielts_p03_writer
      with check (learner_id = (select auth.uid()))', rel);
  end loop;
  foreach rel in array array['learner_profiles','study_sessions','track_state','unit_progress',
    'topic_progress','error_groups']
  loop
    execute format('create policy p03_owner_update on learner_private.%I for update to ielts_p03_writer
      using (learner_id = (select auth.uid())) with check (learner_id = (select auth.uid()))', rel);
  end loop;
end
$$;
grant update (revision, active_track) on learner_private.learner_profiles to ielts_p03_writer;
grant update (status, current_item, attempted_scope, observed_outcomes, next_action, closed_at,
  duration_seconds, revision) on learner_private.study_sessions to ielts_p03_writer;
grant update (current_unit_key, unfinished_item, revision) on learner_private.track_state to ielts_p03_writer;
grant update (event_id, status, evidence_item_ids, last_studied_date, next_action)
  on learner_private.unit_progress to ielts_p03_writer;
grant update (event_id, status, last_studied_date, next_action)
  on learner_private.topic_progress to ielts_p03_writer;
grant update (last_seen, next_action) on learner_private.error_groups to ielts_p03_writer;

-- Serialize administrative grant and intent changes with new submissions.
create function ielts_p03_private.lock_consent_owner()
returns trigger language plpgsql set search_path = pg_catalog, pg_temp as $$
begin
  if tg_op = 'UPDATE' and new.learner_id is distinct from old.learner_id then
    raise exception 'the authorization owner is immutable';
  end if;
  perform from learner_private.learner_profiles
    where learner_id = case when tg_op = 'DELETE' then old.learner_id else new.learner_id end
    for update;
  if tg_op = 'DELETE' then return old; end if;
  return new;
end
$$;
create trigger p03_serialize_permission before insert or update or delete
  on ielts_p03_private.synthetic_permissions for each row execute function ielts_p03_private.lock_consent_owner();
create trigger p03_serialize_intent before insert or update or delete
  on ielts_p03_private.synthetic_save_intents for each row execute function ielts_p03_private.lock_consent_owner();

create function ielts_p03_private.authorized_owner()
returns uuid language sql stable set search_path = pg_catalog, pg_temp as $$
  select s.user_id
  from auth.sessions s
  cross join ielts_p03_private.synthetic_deployment d
  cross join lateral (select current_setting('request.jwt.claims', true)::jsonb as j) c
  where s.user_id = (select auth.uid()) and s.id::text = c.j->>'session_id'
    and s.oauth_client_id is null and not c.j ? 'client_id'
    and (s.not_after is null or s.not_after > statement_timestamp())
    and c.j->>'iss' = d.issuer and c.j->>'aud' = 'authenticated' and c.j->>'role' = 'authenticated'
    and c.j->'is_anonymous' = 'false'::jsonb
    and case when jsonb_typeof(c.j->'exp') = 'number'
      then (c.j->>'exp')::numeric > extract(epoch from statement_timestamp()) else false end
$$;

create function ielts_p03_private.source_document(s learner_private.source_refs)
returns jsonb language sql stable strict set search_path = pg_catalog, pg_temp as $$
  select jsonb_strip_nulls(to_jsonb(s) - array['learner_id','source_ref_id'])
$$;

create function ielts_p03_private.receipt(e learner_private.learning_events, status text)
returns jsonb language sql stable set search_path = pg_catalog, pg_temp as $$
  select jsonb_build_object('status', status, 'event_id', e.event_id, 'batch_id', e.batch_id,
    'committed_revision', e.committed_revision, 'commit_sequence', e.commit_sequence,
    'payload_hash', encode(e.payload_hash, 'hex'),
    'received_at', to_char(e.received_at at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"'))
$$;

-- Runs under the writer's forced RLS at ingress and under the replay operator in the clone.
create function ielts_p03_private.project_v1(e learner_private.learning_events)
returns void language plpgsql set search_path = pg_catalog, pg_temp as $$
declare
  p jsonb := e.payload;
  owner_id uuid := e.learner_id;
  s learner_private.study_sessions%rowtype;
  g learner_private.error_groups%rowtype;
  scope_rules ielts_p03_private.synthetic_source_scopes%rowtype;
  prior_observation timestamptz;
  current_item_id text;
  next_step text;
  measured_duration integer := (p->>'duration_seconds')::numeric::integer;
  evidence_ids learner_private.identifier[];
  item jsonb;
begin
  if e.policy_version <> 'p03-synthetic-v1' or e.contract_version <> 1 then
    raise exception 'POLICY_BLOCKED' using errcode = 'P0301';
  end if;
  if e.session_id is not null and e.event_type <> 'SESSION_OPENED' then
    select * into s from learner_private.study_sessions
    where learner_id = owner_id and session_id = e.session_id;
    if not found then raise exception 'SESSION_NOT_AVAILABLE' using errcode = 'P0301'; end if;
    select observed_at into prior_observation from learner_private.learning_events
    where learner_id = owner_id and session_id = e.session_id and commit_sequence < e.commit_sequence
    order by commit_sequence desc limit 1;
    if e.observed_at < coalesce(prior_observation, s.opened_at) then
      raise exception 'STALE_SESSION_OBSERVATION' using errcode = 'P0302';
    end if;
    if (e.event_type = 'SESSION_RESUMED' and s.status <> 'paused')
       or (e.event_type = 'SESSION_CLOSED' and s.status not in ('active','paused'))
       or (e.event_type not in ('SESSION_RESUMED','SESSION_CLOSED') and s.status <> 'active') then
      raise exception 'INVALID_SESSION_TRANSITION' using errcode = 'P0301';
    end if;
    if e.event_type in ('SESSION_PAUSED','SESSION_RESUMED','SESSION_CLOSED')
       and e.source_ref_id is not null and e.source_ref_id is distinct from s.source_ref_id then
      raise exception 'SESSION_SOURCE_MISMATCH' using errcode = 'P0301';
    end if;
  end if;

  if e.event_type in ('ATTEMPT_RECORDED','UNIT_PROGRESS_UPDATED','TOPIC_PROGRESS_UPDATED') then
    select * into scope_rules from ielts_p03_private.synthetic_source_scopes
      where learner_id = owner_id and source_ref_id = e.source_ref_id;
    if not found then raise exception 'SOURCE_SCOPE_NOT_VERIFIED' using errcode = 'P0301'; end if;
  end if;
  case e.event_type
    when 'SESSION_OPENED' then
      if (p ? 'unit_key' and not p ? 'track_id')
         or (p ? 'track_id' and not exists (select from learner_private.track_state
           where learner_id = owner_id and track_id = p->>'track_id'))
         or (p ? 'unit_key' and not exists (
           select from ielts_p03_private.synthetic_source_scopes
           where learner_id = owner_id and track_id = p->>'track_id' and unit_key = p->>'unit_key'))
         or coalesce(measured_duration, 0) <> 0 then
        raise exception 'INVALID_SESSION_OPEN' using errcode = 'P0301';
      end if;
      insert into learner_private.study_sessions
        (learner_id, session_id, opened_at, local_date, timezone, skill, activity_type, source_ref_id,
         track_id, unit_key, goal, status, current_item, attempted_scope, observed_outcomes,
         next_action, duration_seconds, environment, revision)
      values (owner_id, e.session_id, e.observed_at, e.local_date, e.timezone,
        (p->>'skill')::learner_private.skill, p->>'activity_type', e.source_ref_id,
        p->>'track_id', p->>'unit_key', p->>'goal', 'active', p->>'current_item',
        p->>'attempted_scope', p->>'observed_outcomes', p->>'next_action', measured_duration,
        p->>'environment', e.committed_revision);
    when 'SESSION_PAUSED', 'SESSION_RESUMED', 'SESSION_CLOSED' then
      current_item_id := case when p ? 'current_item' then p->>'current_item' else s.current_item end;
      next_step := case when p ? 'next_action' then p->>'next_action' else s.next_action end;
      if (e.event_type = 'SESSION_CLOSED' and current_item_id is not null
          and coalesce(btrim(next_step), '') = '')
         or (e.event_type = 'SESSION_CLOSED' and s.current_item is not null and current_item_id is null
           and not exists (select from learner_private.practice_attempts a
             join learner_private.attempt_items ai using (learner_id,attempt_id)
             where a.learner_id = owner_id and a.session_id = e.session_id and ai.item_id = s.current_item
               and a.source_ref_id is not distinct from s.source_ref_id and btrim(ai.response_excerpt) <> ''))
         or (measured_duration is not null and (measured_duration < s.duration_seconds
           or measured_duration > extract(epoch from e.observed_at - s.opened_at))) then
        raise exception 'INVALID_SESSION_CHECKPOINT' using errcode = 'P0301';
      end if;
      update learner_private.study_sessions set
        status = case e.event_type when 'SESSION_PAUSED' then 'paused' when 'SESSION_RESUMED' then 'active' else 'closed' end,
        current_item = current_item_id, next_action = next_step,
        attempted_scope = case when p ? 'attempted_scope' then p->>'attempted_scope' else s.attempted_scope end,
        observed_outcomes = case when p ? 'observed_outcomes' then p->>'observed_outcomes' else s.observed_outcomes end,
        duration_seconds = coalesce(measured_duration, s.duration_seconds),
        closed_at = case when e.event_type = 'SESSION_CLOSED' then e.observed_at end,
        revision = e.committed_revision
      where learner_id = owner_id and session_id = e.session_id;
    when 'TRACK_SELECTED' then
      select observed_at into prior_observation from learner_private.learning_events
      where learner_id = owner_id and event_type = 'TRACK_SELECTED' and commit_sequence < e.commit_sequence
      order by commit_sequence desc limit 1;
      if e.observed_at < prior_observation then
        raise exception 'STALE_TRACK_OBSERVATION' using errcode = 'P0302';
      end if;
      insert into learner_private.track_state (learner_id, track_id, revision)
      values (owner_id, p->>'track_id', e.committed_revision)
      on conflict (learner_id, track_id) do update set revision = excluded.revision;
      update learner_private.learner_profiles set active_track = p->>'track_id' where learner_id = owner_id;
    when 'UNIT_PROGRESS_UPDATED', 'TOPIC_PROGRESS_UPDATED' then
      evidence_ids := array(select jsonb_array_elements_text(p->'evidence_item_ids'));
      if (e.event_type = 'UNIT_PROGRESS_UPDATED' and
           (scope_rules.track_id, scope_rules.unit_key) is distinct from (p->>'track_id', p->>'unit_key'))
         or (e.event_type = 'TOPIC_PROGRESS_UPDATED' and scope_rules.topic_id is distinct from p->>'topic_id')
         or not evidence_ids <@ scope_rules.required_item_ids then
        raise exception 'SOURCE_SCOPE_MISMATCH' using errcode = 'P0301';
      end if;
      if e.event_type = 'UNIT_PROGRESS_UPDATED' then
        select l.observed_at into prior_observation from learner_private.unit_progress u
        join learner_private.learning_events l using (learner_id, event_id)
        where u.learner_id = owner_id and u.track_id = p->>'track_id' and u.unit_key = p->>'unit_key';
      else
        select l.observed_at into prior_observation from learner_private.topic_progress t
        join learner_private.learning_events l using (learner_id, event_id)
        where t.learner_id = owner_id and t.topic_id = p->>'topic_id';
      end if;
      if e.observed_at < prior_observation then
        raise exception 'STALE_PROGRESS_OBSERVATION' using errcode = 'P0302';
      end if;
      if (select count(distinct v) from unnest(evidence_ids) v) <> cardinality(evidence_ids)
         or (p->>'status' = 'completed' and
            (not scope_rules.required_item_ids <@ evidence_ids or e.session_id is null or exists (
              select from unnest(evidence_ids) v where not exists (
                select from learner_private.attempt_items ai
                join learner_private.practice_attempts a using (learner_id, attempt_id)
                join learner_private.source_refs attempted on (attempted.learner_id, attempted.source_ref_id) =
                  (a.learner_id, a.source_ref_id)
                join learner_private.source_refs scope on (scope.learner_id, scope.source_ref_id) =
                  (owner_id, e.source_ref_id)
                where ai.learner_id = owner_id and a.session_id = e.session_id and ai.item_id = v
                  and btrim(ai.response_excerpt) <> '' and a.observed_at <= e.observed_at
                  and attempted.ref_kind = scope.ref_kind
                  and (attempted.repository, attempted.commit_sha, attempted.source_path,
                       attempted.source_id, attempted.unit_key, attempted.user_material_id)
                    is not distinct from
                      (scope.repository, scope.commit_sha, scope.source_path,
                       scope.source_id, scope.unit_key, scope.user_material_id)
              )
            ))) then
        raise exception 'COMPLETION_EVIDENCE_REQUIRED' using errcode = 'P0301';
      end if;
      if e.event_type = 'UNIT_PROGRESS_UPDATED' then
        if p->>'current_unit_key' is not null and not exists (
          select from ielts_p03_private.synthetic_source_scopes
          where learner_id = owner_id and track_id = p->>'track_id' and unit_key = p->>'current_unit_key'
        ) then
          raise exception 'SOURCE_SCOPE_MISMATCH' using errcode = 'P0301';
        end if;
        insert into learner_private.unit_progress
          (learner_id, track_id, unit_key, event_id, status, evidence_item_ids, last_studied_date, next_action)
        values (owner_id, p->>'track_id', p->>'unit_key', e.event_id,
          (p->>'status')::learner_private.progress_status, evidence_ids, e.local_date, p->>'next_action')
        on conflict (learner_id, track_id, unit_key) do update set
          event_id = excluded.event_id, status = excluded.status, evidence_item_ids = excluded.evidence_item_ids,
          last_studied_date = excluded.last_studied_date, next_action = excluded.next_action;
        update learner_private.track_state set revision = e.committed_revision,
          current_unit_key = case when p ? 'current_unit_key' then p->>'current_unit_key' else current_unit_key end,
          unfinished_item = case when p ? 'unfinished_item' then p->>'unfinished_item' else unfinished_item end
        where learner_id = owner_id and track_id = p->>'track_id';
      else
        insert into learner_private.topic_progress (learner_id, topic_id, event_id, status, last_studied_date, next_action)
        values (owner_id, p->>'topic_id', e.event_id,
          (p->>'status')::learner_private.progress_status, e.local_date, p->>'next_action')
        on conflict (learner_id, topic_id) do update set event_id = excluded.event_id, status = excluded.status,
          last_studied_date = excluded.last_studied_date, next_action = excluded.next_action;
      end if;
    when 'ITEM_INTRODUCED', 'ITEM_REENCOUNTERED' then
      if e.event_type = 'ITEM_INTRODUCED' then
        if p->'schedule_requested' <> 'false'::jsonb then
          raise exception 'P04_REDUCER_REQUIRED' using errcode = 'P0301';
        end if;
        if p->>'normalization_version' <> 'p03-synthetic-ascii-v1'
           or p->>'expression' !~ '^[A-Za-z]+( [A-Za-z]+)*$'
           or lower((p->>'expression') collate "C") <> p->>'normalized_expression' then
          raise exception 'LEXICAL_IDENTITY_POLICY_BLOCKED' using errcode = 'P0301';
        end if;
        insert into learner_private.learning_items
          (learner_id, entry_key, expression, normalized_expression, normalization_version, pos, sense_key,
           kind, meaning_vi, first_studied_date, first_session_id)
        values (owner_id, e.entry_key, p->>'expression', p->>'normalized_expression',
          p->>'normalization_version', p->>'pos', p->>'sense_key', (p->>'kind')::learner_private.item_kind,
          p->>'meaning_vi', e.local_date, e.session_id);
      else
        select observed_at into prior_observation from learner_private.learning_events
        where learner_id = owner_id and entry_key = e.entry_key and commit_sequence < e.commit_sequence
        order by commit_sequence desc limit 1;
        if not found then raise exception 'ITEM_NOT_AVAILABLE' using errcode = 'P0301'; end if;
        if e.observed_at < prior_observation then
          raise exception 'STALE_ITEM_OBSERVATION' using errcode = 'P0302';
        end if;
      end if;
      insert into learner_private.item_sources (learner_id, entry_key, source_ref_id, event_id, evidence_type)
      values (owner_id, e.entry_key, e.source_ref_id, e.event_id, coalesce(p->>'evidence_type','introduction'))
      on conflict (learner_id, entry_key, source_ref_id) do nothing;
    when 'ATTEMPT_RECORDED' then
      if p ?| array['correct','total','rubric_scores'] or p->>'assessment_status' = 'verified'
         or (s.skill::text not in ('mixed', p->>'skill'))
         or p->>'scope' <> scope_rules.practice_scope
         or measured_duration > extract(epoch from e.observed_at - s.opened_at)
         or jsonb_array_length(p->'items') = 0 or p->>'evidence_medium' <> 'text' then
        raise exception 'UNSUPPORTED_ASSESSMENT' using errcode = 'P0301';
      end if;
      if p->>'attempt_type' in ('unseen','repeat')
         and (p->>'attempt_type' = 'repeat') <> exists (
           select from learner_private.practice_attempts
           where learner_id = owner_id and source_ref_id = e.source_ref_id
             and skill::text = p->>'skill' and scope = p->>'scope' and observed_at <= e.observed_at) then
        raise exception 'ATTEMPT_HISTORY_MISMATCH' using errcode = 'P0301';
      end if;
      if exists (select from learner_private.practice_attempts
          where learner_id = owner_id and source_ref_id = e.source_ref_id
            and skill::text = p->>'skill' and scope = p->>'scope' and observed_at > e.observed_at) then
        raise exception 'STALE_ATTEMPT_OBSERVATION' using errcode = 'P0302';
      end if;
      insert into learner_private.practice_attempts
        (learner_id, attempt_id, event_id, session_id, source_ref_id, skill, scope, attempt_type,
         observed_at, local_date, duration_seconds, evidence_medium, assessment_status, assessment_limits)
      values (owner_id, (p->>'attempt_id')::uuid, e.event_id, e.session_id, e.source_ref_id,
        (p->>'skill')::learner_private.skill, p->>'scope', p->>'attempt_type', e.observed_at,
        e.local_date, measured_duration, p->>'evidence_medium',
        (p->>'assessment_status')::learner_private.assessment_status, p->>'assessment_limits');
      for item in select value from jsonb_array_elements(p->'items')
      loop
        if item->>'verification' = 'verified' or item->>'outcome' in ('correct','incorrect')
           or not (item->>'item_id' = any(scope_rules.required_item_ids))
           or coalesce(btrim(item->>'response_excerpt'), '') = '' then
          raise exception 'UNSUPPORTED_ATTEMPT_ITEM' using errcode = 'P0301';
        end if;
        insert into learner_private.attempt_items
          (learner_id, attempt_id, item_id, response_excerpt, outcome, verification)
        values (owner_id, (p->>'attempt_id')::uuid, item->>'item_id', item->>'response_excerpt',
          item->>'outcome', (item->>'verification')::learner_private.verification);
      end loop;
    when 'ERROR_OBSERVED' then
      if p ?| array['verified_correction','verified_cause','cause_evidence','retest_due']
         or p->>'signature_version' <> 'p03-synthetic-category-v1'
         or p->>'error_signature' <> concat_ws(':', p->>'skill', p->>'category', p->>'question_type')
         or coalesce(btrim(p->>'observed_evidence'), '') = ''
         or (s.skill::text not in ('mixed', p->>'skill'))
         or (p ? 'attempt_id' and not exists (select from learner_private.practice_attempts a
           where a.learner_id = owner_id and a.attempt_id = (p->>'attempt_id')::uuid
             and a.session_id = e.session_id and a.skill::text = p->>'skill' and a.observed_at <= e.observed_at)) then
        raise exception 'ERROR_POLICY_BLOCKED' using errcode = 'P0301';
      end if;
      select * into g from learner_private.error_groups
      where learner_id = owner_id and group_id = (p->>'group_id')::uuid;
      if found and (g.error_signature <> p->>'error_signature' or g.signature_version <> p->>'signature_version'
         or (g.skill::text, g.category::text, g.question_type::text)
           is distinct from (p->>'skill', p->>'category', p->>'question_type') or g.status <> 'open') then
        raise exception 'ERROR_GROUP_CONFLICT' using errcode = 'P0302';
      end if;
      if exists (select from learner_private.error_occurrences o
        join learner_private.learning_events previous using (learner_id, event_id)
        where o.learner_id = owner_id and o.group_id = (p->>'group_id')::uuid
          and previous.observed_at > e.observed_at) then
        raise exception 'STALE_ERROR_OBSERVATION' using errcode = 'P0302';
      end if;
      insert into learner_private.error_groups
        (learner_id, group_id, error_signature, signature_version, skill, category, question_type, status, last_seen, next_action)
      values (owner_id, (p->>'group_id')::uuid, p->>'error_signature', p->>'signature_version',
        (p->>'skill')::learner_private.skill, p->>'category', p->>'question_type', 'open', e.local_date, p->>'next_action')
      on conflict (learner_id, group_id) do update set last_seen = excluded.last_seen,
        next_action = coalesce(excluded.next_action, error_groups.next_action);
      insert into learner_private.error_occurrences
        (learner_id, error_id, event_id, group_id, session_id, attempt_id, attempt_item_id, local_date,
         original_answer, observed_evidence, suspected_cause, principle_ids, correction_procedure)
      values (owner_id, (p->>'error_id')::uuid, e.event_id, (p->>'group_id')::uuid, e.session_id,
        (p->>'attempt_id')::uuid, p->>'attempt_item_id', e.local_date, p->>'original_answer',
        p->>'observed_evidence', p->>'suspected_cause',
        array(select jsonb_array_elements_text(p->'principle_ids')), p->>'correction_procedure');
    else
      raise exception 'MANDATORY_PROJECTOR_UNAVAILABLE' using errcode = 'P0301';
  end case;
end
$$;

create function ielts_p03_private.make_event(
  owner_id uuid, batch uuid, event_position integer, j jsonb, received timestamptz, consent bigint
)
returns learner_private.learning_events language plpgsql stable set search_path = pg_catalog, pg_temp as $$
declare
  e learner_private.learning_events;
begin
  e.learner_id := owner_id;
  e.event_id := (j->>'event_id')::uuid;
  e.batch_id := batch;
  e.batch_position := event_position;
  e.event_type := (j->>'event_type')::learner_private.event_kind;
  e.contract_version := (j->>'contract_version')::numeric::smallint;
  e.policy_version := j->>'policy_version';
  e.observed_at := (j->>'observed_at')::timestamptz;
  e.local_date := (j->>'local_date')::date;
  e.timezone := j->>'timezone';
  e.utc_offset_seconds := (j->>'utc_offset_seconds')::numeric::integer;
  e.received_at := received;
  e.session_id := (j->>'session_id')::uuid;
  if jsonb_typeof(j->'source') = 'object' then
    select source_ref_id into e.source_ref_id from learner_private.source_refs s
    where s.learner_id = owner_id and ielts_p03_private.source_document(s) = j->'source';
    if not found then raise exception 'SOURCE_NOT_VERIFIED' using errcode = 'P0301'; end if;
  end if;
  e.consent_basis := 'explicit';
  e.consent_version := consent;
  e.expected_revision := (j->>'expected_revision')::numeric::bigint;
  e.committed_revision := e.expected_revision + 1;
  e.commit_sequence := e.committed_revision;
  e.payload := j->'payload';
  e.payload_hash := sha256(convert_to(e.payload::text, 'UTF8'));
  if e.event_type in ('ITEM_INTRODUCED','ITEM_REENCOUNTERED','ITEM_ASSESSED') then
    e.entry_key := e.payload->>'entry_key';
  end if;
  e.import_id := (j->>'import_id')::uuid;
  e.correction_of_event_id := (j->>'correction_of_event_id')::uuid;
  return e;
end
$$;

create function ielts_p03_api.submit_learning_events(json)
returns jsonb language plpgsql security definer
set search_path = pg_catalog, pg_temp
set lock_timeout = '750ms'
as $$
declare
  owner_id uuid := ielts_p03_private.authorized_owner();
  request jsonb;
  events jsonb;
  j jsonb;
  batch uuid;
  n integer;
  pos integer;
  e learner_private.learning_events;
  profile learner_private.learner_profiles;
  previous learner_private.submission_batches;
  intent ielts_p03_private.synthetic_save_intents;
  permissions ielts_p03_private.synthetic_permissions;
  ingress timestamptz := statement_timestamp();
  receipts jsonb;
  result_status text;
  code text;
begin
  if owner_id is null then raise exception 'learner permission denied' using errcode = '42501'; end if;
  select * into permissions from ielts_p03_private.synthetic_permissions where learner_id = owner_id;
  if not coalesce(permissions.can_write or permissions.can_read_receipts, false) then
    raise exception 'learner permission denied' using errcode = '42501';
  end if;

  if $1 is null or octet_length($1::text) > 262144 or not ($1::text is json object with unique keys) then
    return jsonb_build_object('status','REJECTED','code','INVALID_REQUEST');
  end if;
  request := $1::jsonb;
  events := request->'events';
  if request - array['events','batch_id'] <> '{}'::jsonb
     or jsonb_typeof(request->'batch_id') is distinct from 'string'
     or request->>'batch_id' !~ '^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$'
     or jsonb_typeof(events) is distinct from 'array' then
    return jsonb_build_object('status','REJECTED','code','INVALID_REQUEST');
  end if;
  batch := (request->>'batch_id')::uuid;
  n := jsonb_array_length(events);
  if n not between 1 and 100 or exists (
    with recursive children(value, depth) as (
      select request, 1
      union all
      select child.value, c.depth + 1
      from children c
      cross join lateral (
        select value from jsonb_each(case when jsonb_typeof(c.value) = 'object' then c.value else '{}'::jsonb end)
        union all
        select value from jsonb_array_elements(case when jsonb_typeof(c.value) = 'array' then c.value else '[]'::jsonb end)
      ) child
      where c.depth <= 16
    )
    select from children where depth > 16
  ) then
    raise exception 'INVALID_REQUEST' using errcode = 'P0301';
  end if;

  for j, pos in select value, ordinality from jsonb_array_elements(events) with ordinality
  loop
    if jsonb_typeof(j) <> 'object'
       or not j ?& array['event_id','event_type','contract_version','policy_version','observed_at',
                        'local_date','timezone','utc_offset_seconds','expected_revision','payload']
       or j - array['event_id','event_type','contract_version','policy_version','observed_at','local_date',
                    'timezone','utc_offset_seconds','expected_revision','payload','session_id','source',
                    'import_id','correction_of_event_id'] <> '{}'::jsonb
       or jsonb_typeof(j->'event_id') is distinct from 'string'
       or j->>'event_id' !~ '^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$'
       or j->'contract_version' <> '1'::jsonb
       or jsonb_typeof(j->'expected_revision') is distinct from 'number'
       or jsonb_typeof(j->'payload') is distinct from 'object'
       or octet_length((j->'payload')::text) > 32768 then
      raise exception 'INVALID_EVENT' using errcode = 'P0301';
    end if;
    if not coalesce(learner_private.valid_payload_v1(
      (j->>'event_type')::learner_private.event_kind, j->'payload'), false) then
      raise exception 'INVALID_EVENT' using errcode = 'P0301';
    end if;
  end loop;
  pos := null;
  if (select count(distinct value->>'event_id') from jsonb_array_elements(events)) <> n then
    raise exception 'DUPLICATE_EVENT_ID' using errcode = 'P0301';
  end if;

  select * into profile from learner_private.learner_profiles
    where learner_id = owner_id for update;
  if not found or ielts_p03_private.authorized_owner() is distinct from owner_id then
    raise exception 'learner permission denied' using errcode = '42501';
  end if;
  select * into permissions from ielts_p03_private.synthetic_permissions where learner_id = owner_id;
  select * into previous from learner_private.submission_batches
    where learner_id = owner_id and batch_id = batch;

  if found then
    if permissions.can_read_receipts is distinct from true then
      raise exception 'learner permission denied' using errcode = '42501';
    end if;
    if previous.p03_request_events is distinct from events
       or (select count(*) from learner_private.learning_events l
           join jsonb_array_elements(events) with ordinality r(value, i) on l.batch_position = r.i
           where l.learner_id = owner_id and l.batch_id = batch
             and l.event_id::text = r.value->>'event_id' and l.payload = r.value->'payload'
             and l.payload_hash = sha256(convert_to((r.value->'payload')::text, 'UTF8'))) <> n then
      raise exception 'BATCH_MISMATCH' using errcode = 'P0302';
    end if;
    result_status := 'ALREADY_COMMITTED';
  else
    if permissions.can_write is distinct from true then
      raise exception 'learner permission denied' using errcode = '42501';
    end if;
    if exists (select from learner_private.learning_events l
        join jsonb_array_elements(events) j(value) on l.event_id = (j.value->>'event_id')::uuid
        where l.learner_id = owner_id) then
      raise exception 'EVENT_ALREADY_USED' using errcode = 'P0302';
    end if;
    select * into intent from ielts_p03_private.synthetic_save_intents
      where learner_id = owner_id and batch_id = batch;
    if not found or intent.revoked or intent.expires_at <= clock_timestamp()
       or intent.consent_version <> profile.consent_version or intent.approved_events <> events
       or exists (select from jsonb_array_elements(events) with ordinality a(value,i)
         where sha256(convert_to((a.value->'payload')::text, 'UTF8')) <>
           sha256(convert_to((intent.approved_events->((a.i - 1)::integer)->'payload')::text, 'UTF8'))) then
      raise exception 'SAVE_INTENT_REQUIRED' using errcode = 'P0301';
    end if;
    if (events->0->>'expected_revision')::numeric <> profile.revision then
      raise exception 'STALE_REVISION' using errcode = 'P0302';
    end if;
    if profile.revision > 0 and not exists (
      select from learner_private.learning_events l join learner_private.submission_batches b using (learner_id,batch_id)
      where l.learner_id = owner_id and l.commit_sequence = profile.revision and b.p03_request_events is not null
    ) then
      raise exception 'HISTORY_NOT_SUPPORTED' using errcode = 'P0301';
    end if;
    if profile.revision > 9007199254740991 - n then
      raise exception 'REVISION_LIMIT' using errcode = 'P0301';
    end if;
    if not exists (select from learner_private.policy_versions where policy_version = 'p03-synthetic-v1'
       and contract_version = 1 and reducer_version = 'p03-project-v1' and policy_status = 'draft') then
      raise exception 'POLICY_BLOCKED' using errcode = 'P0301';
    end if;

    if not exists (select from pg_timezone_names z where z.name = profile.timezone
       and z.name !~ '^(posix|right)/') then
      raise exception 'INVALID_OBSERVATION_TIME' using errcode = 'P0301';
    end if;
    insert into learner_private.submission_batches (learner_id,batch_id,event_count,received_at,p03_request_events)
    values (owner_id,batch,n,ingress,events);
    for j, pos in select value, ordinality from jsonb_array_elements(events) with ordinality
    loop
      if (j->>'expected_revision')::numeric <> profile.revision + pos - 1 then
        raise exception 'NONCONSECUTIVE_REVISION' using errcode = 'P0302';
      end if;
      if j->>'policy_version' is distinct from 'p03-synthetic-v1' then
        raise exception 'POLICY_BLOCKED' using errcode = 'P0301';
      end if;
      if j->>'event_type' = 'ITEM_ASSESSED' then
        raise exception 'P04_REDUCER_REQUIRED' using errcode = 'P0301';
      end if;
      if j->>'event_type' in ('CONSENT_CHANGED','ERROR_RETESTED','LEGACY_BASELINE_IMPORTED','CORRECTION_APPLIED') then
        raise exception 'MANDATORY_PROJECTOR_UNAVAILABLE' using errcode = 'P0301';
      end if;
      e := ielts_p03_private.make_event(owner_id, batch, pos, j, ingress, intent.consent_version);
      if e.timezone is distinct from profile.timezone or e.observed_at is null or e.observed_at > ingress
        or e.local_date is distinct from (e.observed_at at time zone e.timezone)::date
        or e.utc_offset_seconds is distinct from extract(epoch from
          (e.observed_at at time zone e.timezone) - (e.observed_at at time zone 'UTC')) then
        raise exception 'INVALID_OBSERVATION_TIME' using errcode = 'P0301';
      end if;
      insert into learner_private.learning_events
        (learner_id,event_id,batch_id,batch_position,event_type,contract_version,policy_version,observed_at,
         local_date,timezone,utc_offset_seconds,received_at,session_id,source_ref_id,consent_basis,consent_version,
         expected_revision,committed_revision,commit_sequence,payload,payload_hash,import_id,correction_of_event_id)
      values (e.learner_id,e.event_id,e.batch_id,e.batch_position,e.event_type,e.contract_version,e.policy_version,
        e.observed_at,e.local_date,e.timezone,e.utc_offset_seconds,e.received_at,e.session_id,e.source_ref_id,
        e.consent_basis,e.consent_version,e.expected_revision,e.committed_revision,e.commit_sequence,e.payload,
        e.payload_hash,e.import_id,e.correction_of_event_id);
      perform ielts_p03_private.project_v1(e);
    end loop;
    update learner_private.learner_profiles set revision = profile.revision + n where learner_id = owner_id;
    pos := null;
    set constraints all immediate;
    result_status := 'COMMITTED';
  end if;

  select jsonb_agg(ielts_p03_private.receipt(l, result_status) order by l.batch_position)
    into receipts from learner_private.learning_events l where l.learner_id = owner_id and l.batch_id = batch;
  return jsonb_build_object('status', result_status, 'batch_id', batch, 'policy_version', 'p03-synthetic-v1',
    'committed_revision', (receipts->-1->'committed_revision'), 'receipts', receipts);
exception
  when sqlstate 'P0301' or sqlstate 'P0302' then
    return jsonb_strip_nulls(jsonb_build_object(
      'status', case sqlstate when 'P0302' then 'CONFLICT' else 'REJECTED' end,
      'batch_id', batch, 'code', sqlerrm, 'event_position', pos,
      'current_revision', case when sqlstate = 'P0302' then profile.revision end));
  when lock_not_available or serialization_failure or deadlock_detected then
    return jsonb_strip_nulls(jsonb_build_object('status','CONFLICT','code','RETRY_TRANSACTION','batch_id',batch));
  when integrity_constraint_violation or data_exception then
    code := case sqlstate when '23505' then 'IDENTITY_CONFLICT' when '23503' then 'REFERENCE_NOT_AVAILABLE'
      else 'INVALID_EVENT_DATA' end;
    return jsonb_strip_nulls(jsonb_build_object('status',
      case code when 'IDENTITY_CONFLICT' then 'CONFLICT' else 'REJECTED' end,
      'batch_id',batch,'code',code,'event_position',pos,
      'current_revision',case when code = 'IDENTITY_CONFLICT' then profile.revision end));
  when insufficient_privilege then
    raise exception 'learner permission denied' using errcode = '42501';
  when others then
    -- Never forward constraint details, submitted evidence, or internal SQL to the caller.
    return jsonb_strip_nulls(jsonb_build_object('status','REJECTED','code','TRANSACTION_FAILED','batch_id',batch));
end
$$;

create function ielts_p03_api.get_event_receipt(requested_event_id uuid)
returns jsonb language plpgsql stable security definer set search_path = pg_catalog, pg_temp as $$
declare owner_id uuid := ielts_p03_private.authorized_owner();
begin
  if not exists (select from ielts_p03_private.synthetic_permissions
    where learner_id = owner_id and can_read_receipts) then
    raise exception 'learner permission denied' using errcode = '42501';
  end if;
  return (select ielts_p03_private.receipt(e, 'COMMITTED') || jsonb_build_object('policy_version', e.policy_version)
    from learner_private.learning_events e
    join learner_private.submission_batches b using (learner_id,batch_id)
    where e.learner_id = owner_id and e.event_id = requested_event_id and b.p03_request_events is not null);
end
$$;

create function ielts_p03_api.get_my_sessions(requested_session_id uuid default null)
returns jsonb language plpgsql stable security definer set search_path = pg_catalog, pg_temp as $$
declare owner_id uuid := ielts_p03_private.authorized_owner();
begin
  if not exists (select from ielts_p03_private.synthetic_permissions
    where learner_id = owner_id and can_read_receipts) then
    raise exception 'learner permission denied' using errcode = '42501';
  end if;
  return (select coalesce(jsonb_agg(
    (to_jsonb(c) - 'learner_id') || jsonb_build_object('can_resume', c.status = 'paused',
      'source', ielts_p03_private.source_document(r))
    order by c.revision desc, c.session_id), '[]'::jsonb)
    from (select s.* from learner_private.study_sessions s
          where s.learner_id = owner_id and
            (case when requested_session_id is not null then s.session_id = requested_session_id
             else s.status in ('active','paused') or (s.status = 'closed' and s.current_item is not null) end)
          order by s.revision desc, s.session_id limit 20) c
    left join learner_private.source_refs r on (r.learner_id,r.source_ref_id) = (c.learner_id,c.source_ref_id));
end
$$;

revoke execute on all functions in schema ielts_p03_api, ielts_p03_private
  from public, anon, authenticated, service_role;
grant execute on function ielts_p03_private.authorized_owner(),
  ielts_p03_private.source_document(learner_private.source_refs),
  ielts_p03_private.receipt(learner_private.learning_events,text),
  ielts_p03_private.project_v1(learner_private.learning_events),
  ielts_p03_private.make_event(uuid,uuid,integer,jsonb,timestamptz,bigint) to ielts_p03_writer;
grant usage, create on schema ielts_p03_api to ielts_p03_writer;
grant ielts_p03_writer to postgres with inherit false, set true;
alter function ielts_p03_api.submit_learning_events(json) owner to ielts_p03_writer;
alter function ielts_p03_api.get_event_receipt(uuid) owner to ielts_p03_writer;
alter function ielts_p03_api.get_my_sessions(uuid) owner to ielts_p03_writer;
grant ielts_p03_writer to postgres with inherit false, set false;
revoke create on schema ielts_p03_api from ielts_p03_writer;
