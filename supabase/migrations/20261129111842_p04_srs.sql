-- Use the P03 local writer and RPC. P04 requires a separate, operator-issued observation attestation.
insert into learner_private.policy_versions values
  ('learning-policy-v1', 1, 'p04-srs-v1', array[1,2,3,7,16,30]::smallint[], 'approved');

create schema ielts_p04_private;
revoke all on schema ielts_p04_private from public, anon, authenticated, service_role;
grant usage on schema ielts_p04_private to ielts_p03_writer;

create table ielts_p04_private.p04_observations (
  learner_id uuid not null references learner_private.learner_profiles,
  observation_id uuid not null,
  event_id uuid not null,
  introduction_event_id uuid not null,
  event_document jsonb not null check (jsonb_typeof(event_document) = 'object'),
  scheduled_eligible boolean not null,
  actual_response boolean not null,
  independent boolean not null,
  verified_outcome learner_private.outcome,
  verified_new_context boolean not null,
  primary key (learner_id, observation_id),
  unique (learner_id, event_id)
);
alter table ielts_p04_private.p04_observations enable row level security;
alter table ielts_p04_private.p04_observations force row level security;
revoke all on ielts_p04_private.p04_observations from public, anon, authenticated, service_role;
grant select on ielts_p04_private.p04_observations to ielts_p03_writer;
create policy p04_owner_read on ielts_p04_private.p04_observations for select to ielts_p03_writer
  using (learner_id = (select auth.uid()));
-- Attestations are inserted once by the isolated fixture operator, serialized with submissions.
create trigger p04_serialize_attestation before insert on ielts_p04_private.p04_observations
  for each row execute function ielts_p03_private.lock_consent_owner();

grant select, insert on learner_private.vocabulary_state, learner_private.review_history to ielts_p03_writer;
grant update (level, review_stage, last_outcome, last_review_date, next_review_date, review_count,
  lapse_count, last_advanced_date, revision) on learner_private.vocabulary_state to ielts_p03_writer;

create policy p04_owner_read on learner_private.vocabulary_state for select to ielts_p03_writer
  using (learner_id = (select auth.uid()));
create policy p04_owner_read on learner_private.review_history for select to ielts_p03_writer
  using (learner_id = (select auth.uid()));
create policy p04_owner_insert on learner_private.vocabulary_state for insert to ielts_p03_writer
  with check (learner_id = (select auth.uid()));
create policy p04_owner_insert on learner_private.review_history for insert to ielts_p03_writer
  with check (learner_id = (select auth.uid()));
create policy p04_owner_update on learner_private.vocabulary_state for update to ielts_p03_writer
  using (learner_id = (select auth.uid())) with check (learner_id = (select auth.uid()));

create unique index p04_one_count_per_day on learner_private.review_history (learner_id, entry_key, local_date)
  where counted_review;

create function ielts_p03_private.p04_reduce(
  prior learner_private.vocabulary_state, observed learner_private.outcome, day date,
  prior_assessment boolean, counted_day boolean, committed_revision bigint
)
returns table (state learner_private.vocabulary_state, timing text, counted_review boolean, counted_lapse boolean)
language plpgsql immutable set search_path = pg_catalog, pg_temp as $$
declare
  tomorrow date := day + 1;
begin
  state := prior;
  state.revision := committed_revision;

  if observed = 'not_assessed' then
    state.level := 0;
    state.review_stage := 0;
    state.last_outcome := observed;
    state.next_review_date := tomorrow;
    state.review_count := 0;
    state.lapse_count := 0;
    return next;
    return;
  end if;

  timing := case when not prior_assessment then 'initial'
    when counted_day then 'same_day'
    when day < prior.next_review_date then 'early' else 'due' end;
  counted_review := not counted_day;
  counted_lapse := observed = 'failed';
  state.level := case observed when 'failed' then 0 when 'assisted' then 1
    when 'recalled' then 2 when 'productive' then 3 end;
  state.last_outcome := observed;
  state.last_review_date := day;
  state.review_count := prior.review_count + counted_review::integer;
  state.lapse_count := prior.lapse_count + counted_lapse::integer;

  if counted_lapse or not prior_assessment then
    state.review_stage := 0;
    state.next_review_date := tomorrow;
  elsif observed = 'assisted' then
    state.next_review_date := case when day >= prior.next_review_date then tomorrow
      else least(prior.next_review_date, tomorrow) end;
  elsif timing = 'due' then
    state.review_stage := least(prior.review_stage + 1, 5);
    state.next_review_date := day + (array[1,2,3,7,16,30])[state.review_stage + 1];
    if state.review_stage > prior.review_stage then
      state.last_advanced_date := day;
    end if;
  end if;
  return next;
end
$$;

create function ielts_p03_private.append_event(e learner_private.learning_events)
returns void language plpgsql set search_path = pg_catalog, pg_temp as $$
begin
  insert into learner_private.learning_events
    (learner_id,event_id,batch_id,batch_position,event_type,contract_version,policy_version,observed_at,
     local_date,timezone,utc_offset_seconds,received_at,session_id,source_ref_id,consent_basis,consent_version,
     expected_revision,committed_revision,commit_sequence,payload,payload_hash,import_id,correction_of_event_id)
  values (e.learner_id,e.event_id,e.batch_id,e.batch_position,e.event_type,e.contract_version,e.policy_version,
    e.observed_at,e.local_date,e.timezone,e.utc_offset_seconds,e.received_at,e.session_id,e.source_ref_id,
    e.consent_basis,e.consent_version,e.expected_revision,e.committed_revision,e.commit_sequence,e.payload,
    e.payload_hash,e.import_id,e.correction_of_event_id);
end
$$;

create function ielts_p03_private.project_p04(e learner_private.learning_events, document jsonb,
  write_ledger boolean)
returns void language plpgsql set search_path = pg_catalog, pg_temp as $$
declare
  p jsonb := e.payload;
  proof ielts_p04_private.p04_observations;
  prior learner_private.vocabulary_state;
  next_state learner_private.vocabulary_state;
  transition record;
  latest timestamptz;
  assessed boolean;
  counted_day boolean;
  initialize_schedule boolean := e.event_type = 'ITEM_INTRODUCED' and (p->>'schedule_requested')::boolean;
begin
  if e.event_type not in ('ITEM_INTRODUCED','ITEM_REENCOUNTERED','ITEM_ASSESSED') then
    raise exception 'POLICY_EVENT_UNSUPPORTED' using errcode = 'P0301';
  end if;

  if e.event_type = 'ITEM_ASSESSED' and (
    p->>'outcome' not in ('failed','assisted','recalled','productive')
    or (p->>'outcome' = 'assisted' and p->>'assistance' = 'none')
    or (p->>'outcome' in ('recalled','productive') and p->>'assistance' <> 'none')
    or (p->>'outcome' = 'productive' and p->'new_context' <> 'true'::jsonb)
  ) then
    raise exception 'INVALID_EVENT_DATA' using errcode = 'P0301';
  end if;

  select * into proof from ielts_p04_private.p04_observations a
  where (a.learner_id, a.event_id) = (e.learner_id, e.event_id);
  if not found or proof.event_document::text is distinct from document::text then
    raise exception 'OBSERVATION_NOT_ATTESTED' using errcode = 'P0301';
  end if;
  if not exists (select from learner_private.study_sessions s
      where (s.learner_id, s.session_id) = (e.learner_id, e.session_id)
        and s.status = 'active' and e.observed_at >= s.opened_at) or e.source_ref_id is null then
    raise exception 'ACTIVE_SESSION_AND_SOURCE_REQUIRED' using errcode = 'P0301';
  end if;

  select l.observed_at into latest from learner_private.learning_events l
    where l.learner_id = e.learner_id and l.session_id = e.session_id and l.commit_sequence < e.commit_sequence
    order by l.commit_sequence desc limit 1;
  if e.observed_at < latest then
    raise exception 'STALE_SESSION_OBSERVATION' using errcode = 'P0302';
  end if;
  select l.observed_at into latest from learner_private.learning_events l
    where l.learner_id = e.learner_id and l.entry_key = e.entry_key and l.commit_sequence < e.commit_sequence
    order by l.commit_sequence desc limit 1;
  if e.observed_at < latest then
    raise exception 'STALE_ITEM_OBSERVATION' using errcode = 'P0302';
  end if;

  if e.event_type = 'ITEM_INTRODUCED' then
    if proof.introduction_event_id <> e.event_id
       or p->>'normalization_version' <> 'lexical-nfkc-casefold-u15-v1'
       or p->>'kind' <> 'vocabulary' then
      raise exception 'LEXICAL_IDENTITY_POLICY_BLOCKED' using errcode = 'P0301';
    end if;
    if initialize_schedule and not proof.scheduled_eligible then
      raise exception 'SCHEDULE_ELIGIBILITY_REQUIRED' using errcode = 'P0301';
    end if;
    if initialize_schedule then
      prior.learner_id := e.learner_id;
      prior.entry_key := e.entry_key;
      prior.policy_version := e.policy_version;
      select (r.state).* into next_state from ielts_p03_private.p04_reduce(
        prior, 'not_assessed', e.local_date, false, false, e.committed_revision) r;
    end if;
  else
    if not exists (select from learner_private.learning_events l
        join learner_private.learning_items i using (learner_id, entry_key)
        where l.learner_id = e.learner_id and l.entry_key = e.entry_key
          and l.event_id = proof.introduction_event_id and l.commit_sequence < e.commit_sequence
          and l.event_type = 'ITEM_INTRODUCED' and l.policy_version = e.policy_version
          and i.import_id is null and i.kind = 'vocabulary'
          and i.normalization_version = 'lexical-nfkc-casefold-u15-v1') then
      raise exception 'ITEM_IDENTITY_NOT_VERIFIED' using errcode = 'P0301';
    end if;
  end if;

  if e.event_type = 'ITEM_ASSESSED' then
    if not proof.actual_response or not proof.scheduled_eligible
       or proof.verified_outcome::text is distinct from p->>'outcome'
       or coalesce(btrim(p->>'evidence'), '') = ''
       or char_length(p->>'evidence') > 1000
       or (p->>'outcome' = 'assisted' and proof.independent)
       or (p->>'outcome' in ('recalled','productive') and not proof.independent)
       or (p->>'outcome' = 'productive' and not proof.verified_new_context) then
      raise exception 'ASSESSMENT_EVIDENCE_REQUIRED' using errcode = 'P0301';
    end if;
    if not exists (select from learner_private.item_sources s
        where (s.learner_id, s.entry_key, s.source_ref_id) = (e.learner_id, e.entry_key, e.source_ref_id)) then
      raise exception 'ASSESSMENT_SOURCE_NOT_LINKED' using errcode = 'P0301';
    end if;
    select * into prior from learner_private.vocabulary_state v
      where (v.learner_id, v.entry_key) = (e.learner_id, e.entry_key);
    if not found or prior.policy_version <> e.policy_version or prior.next_review_date is null
       or prior.level is null or prior.review_stage is null or prior.last_outcome is null
       or prior.review_count is null or prior.lapse_count is null then
      raise exception 'SRS_STATE_NOT_AVAILABLE' using errcode = 'P0301';
    end if;

    select exists (select from learner_private.review_history h
        where (h.learner_id, h.entry_key) = (e.learner_id, e.entry_key)),
      exists (select from learner_private.review_history h
        where (h.learner_id, h.entry_key, h.local_date) = (e.learner_id, e.entry_key, e.local_date)
          and h.counted_review)
      into assessed, counted_day;
    if assessed is distinct from (prior.last_review_date is not null and prior.review_count > 0
        and prior.last_outcome <> 'not_assessed') then
      raise exception 'SRS_HISTORY_NOT_SUPPORTED' using errcode = 'P0301';
    end if;
    select * into transition from ielts_p03_private.p04_reduce(prior, proof.verified_outcome,
      e.local_date, assessed, counted_day, e.committed_revision);
    next_state := transition.state;
  end if;

  if write_ledger then
    perform ielts_p03_private.append_event(e);
  end if;

  if e.event_type = 'ITEM_INTRODUCED' then
    insert into learner_private.learning_items
      (learner_id, entry_key, expression, normalized_expression, normalization_version, pos, sense_key,
       kind, meaning_vi, first_studied_date, first_session_id)
    values (e.learner_id, e.entry_key, p->>'expression', p->>'normalized_expression',
      p->>'normalization_version', p->>'pos', p->>'sense_key', 'vocabulary', p->>'meaning_vi',
      e.local_date, e.session_id);
    if initialize_schedule then
      insert into learner_private.vocabulary_state select (next_state).*;
    end if;
  elsif e.event_type = 'ITEM_ASSESSED' then
    update learner_private.vocabulary_state v set
      level = next_state.level, review_stage = next_state.review_stage, last_outcome = next_state.last_outcome,
      last_review_date = next_state.last_review_date, next_review_date = next_state.next_review_date,
      review_count = next_state.review_count, lapse_count = next_state.lapse_count,
      last_advanced_date = next_state.last_advanced_date, revision = next_state.revision
      where (v.learner_id, v.entry_key) = (e.learner_id, e.entry_key);
    insert into learner_private.review_history
      (learner_id, event_id, entry_key, local_date, assessment_kind, timing, outcome, previous_level, new_level,
       previous_stage, new_stage, previous_due, new_due, counted_review, counted_lapse)
    values (e.learner_id, e.event_id, e.entry_key, e.local_date, p->>'assessment_kind', transition.timing,
      next_state.last_outcome, prior.level, next_state.level, prior.review_stage, next_state.review_stage,
      prior.next_review_date, next_state.next_review_date, transition.counted_review, transition.counted_lapse);
  end if;

  if e.event_type in ('ITEM_INTRODUCED','ITEM_REENCOUNTERED') then
    insert into learner_private.item_sources (learner_id, entry_key, source_ref_id, event_id, evidence_type)
    values (e.learner_id, e.entry_key, e.source_ref_id, e.event_id, coalesce(p->>'evidence_type','introduction'))
    on conflict (learner_id, entry_key, source_ref_id) do nothing;
  end if;
end
$$;

create function ielts_p03_private.resolve_reducer(requested_policy text, requested_contract smallint)
returns text language sql stable set search_path = pg_catalog, pg_temp as $$
  select reducer_version from learner_private.policy_versions
  where policy_version = requested_policy and contract_version = requested_contract and contract_version = 1
    and ((policy_version, reducer_version, policy_status) =
         ('p03-synthetic-v1', 'p03-project-v1', 'draft')
      or ((policy_version, reducer_version, policy_status) =
         ('learning-policy-v1', 'p04-srs-v1', 'approved')
        and intervals_days = array[1,2,3,7,16,30]::smallint[]))
$$;

create function ielts_p03_private.project_versioned(e learner_private.learning_events, document jsonb,
  write_ledger boolean)
returns void language plpgsql set search_path = pg_catalog, pg_temp as $$
begin
  case ielts_p03_private.resolve_reducer(e.policy_version, e.contract_version)
    when 'p03-project-v1' then
      if e.event_type = 'ITEM_REENCOUNTERED' and exists (
        select from learner_private.learning_items i where (i.learner_id, i.entry_key) = (e.learner_id, e.entry_key)
          and i.normalization_version = 'lexical-nfkc-casefold-u15-v1'
      ) then
        raise exception 'ITEM_POLICY_MISMATCH' using errcode = 'P0301';
      end if;
      if write_ledger then
        perform ielts_p03_private.append_event(e);
      end if;
      perform ielts_p03_private.project_v1(e);
    when 'p04-srs-v1' then
      perform ielts_p03_private.project_p04(e, document, write_ledger);
    else
      raise exception 'POLICY_BLOCKED' using errcode = 'P0301';
  end case;
end
$$;

revoke execute on function ielts_p03_private.p04_reduce(learner_private.vocabulary_state,
  learner_private.outcome,date,boolean,boolean,bigint),
  ielts_p03_private.append_event(learner_private.learning_events),
  ielts_p03_private.project_p04(learner_private.learning_events,jsonb,boolean),
  ielts_p03_private.resolve_reducer(text,smallint),
  ielts_p03_private.project_versioned(learner_private.learning_events,jsonb,boolean)
  from public, anon, authenticated, service_role;
grant execute on function ielts_p03_private.p04_reduce(learner_private.vocabulary_state,
  learner_private.outcome,date,boolean,boolean,bigint),
  ielts_p03_private.append_event(learner_private.learning_events),
  ielts_p03_private.project_p04(learner_private.learning_events,jsonb,boolean),
  ielts_p03_private.resolve_reducer(text,smallint),
  ielts_p03_private.project_versioned(learner_private.learning_events,jsonb,boolean) to ielts_p03_writer;

-- Reuse the existing RPC signature, owner, ACL and transaction ordering.
grant usage, create on schema ielts_p03_api to ielts_p03_writer;
grant ielts_p03_writer to postgres with inherit false, set true;
set local role ielts_p03_writer;
create or replace function ielts_p03_api.submit_learning_events(json)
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
  batch_policy text;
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
    if ielts_p03_private.resolve_reducer(events->0->>'policy_version', 1::smallint) is null then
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
      if j->>'policy_version' is distinct from events->0->>'policy_version' then
        raise exception 'MIXED_BATCH_POLICIES' using errcode = 'P0301';
      end if;
      if j->>'policy_version' = 'p03-synthetic-v1' and j->>'event_type' = 'ITEM_ASSESSED' then
        raise exception 'P04_REDUCER_REQUIRED' using errcode = 'P0301';
      end if;
      if j->>'policy_version' = 'learning-policy-v1' and (
        coalesce(j->>'observed_at', '') !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,6})?Z$'
        or coalesce(j->>'local_date', '') !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$'
        or jsonb_typeof(j->'utc_offset_seconds') <> 'number'
        or (j->>'utc_offset_seconds')::numeric <> trunc((j->>'utc_offset_seconds')::numeric)
      ) then
        raise exception 'INVALID_OBSERVATION_TIME' using errcode = 'P0301';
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
      perform ielts_p03_private.project_versioned(e, j, true);
    end loop;
    update learner_private.learner_profiles set revision = profile.revision + n where learner_id = owner_id;
    pos := null;
    set constraints all immediate;
    result_status := 'COMMITTED';
  end if;

  select jsonb_agg(ielts_p03_private.receipt(l, result_status) order by l.batch_position),
      min(l.policy_version)
    into receipts, batch_policy from learner_private.learning_events l where l.learner_id = owner_id and l.batch_id = batch;
  return jsonb_build_object('status', result_status, 'batch_id', batch, 'policy_version', batch_policy,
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
reset role;
grant ielts_p03_writer to postgres with inherit false, set false;
revoke create on schema ielts_p03_api from ielts_p03_writer;
