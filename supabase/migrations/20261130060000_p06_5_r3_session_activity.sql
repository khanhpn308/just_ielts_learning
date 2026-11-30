-- R3 corrective migration: durable session-level activity registry and qualified reconciliation.
-- Preserves committed R2 data, historical manifests, grants, receipts, fences and pending observations.

create table ielts_p065_private.session_states (
  learner_id uuid not null,
  installation_id uuid not null,
  session_id uuid not null,
  activity_revision bigint not null default 0 check (activity_revision >= 0),
  intake_revision bigint not null default 0 check (intake_revision >= 0),
  updated_at timestamptz not null default clock_timestamp(),
  primary key (learner_id,installation_id,session_id),
  foreign key (installation_id,learner_id,session_id)
    references ielts_p063_private.contexts (installation_id,owner_id,session_id)
);

create table ielts_p065_private.session_activities (
  learner_id uuid not null,
  installation_id uuid not null,
  session_id uuid not null,
  activity_id uuid not null,
  action_id uuid not null,
  exercise_id uuid,
  kind text not null check (kind in (
    'begin_reading','begin_recall','hinted_recall','present','activity','submit','introduce','encounter'
  )),
  client text not null check (octet_length(client) between 1 and 80),
  resource text not null check (octet_length(resource) between 1 and 240),
  auth_session_id uuid,
  state text not null check (state in (
    'COORDINATED','PRESENTED','CAPTURE_PENDING','CAPTURE_UNCERTAIN',
    'CAPTURED','VALIDATED','UNSUPPORTED','ACCOUNTED','QUALIFIED_DEFERRED','REJECTED'
  )),
  observation_id uuid,
  observed_at timestamptz,
  event_id uuid,
  disposition_id uuid,
  disposition_reason text check (disposition_reason is null or disposition_reason ~ '^[A-Z0-9_]{1,80}$'),
  created_at timestamptz not null default clock_timestamp(),
  updated_at timestamptz not null default clock_timestamp(),
  primary key (learner_id,installation_id,session_id,activity_id),
  unique (learner_id,installation_id,session_id,action_id),
  foreign key (installation_id,learner_id,session_id)
    references ielts_p063_private.contexts (installation_id,owner_id,session_id)
);
create index p065_open_session_activities on ielts_p065_private.session_activities
  (learner_id,installation_id,session_id,created_at,activity_id)
  where state not in ('ACCOUNTED','QUALIFIED_DEFERRED','REJECTED');

create table ielts_p065_private.activity_dispositions (
  learner_id uuid not null,
  installation_id uuid not null,
  session_id uuid not null,
  disposition_id uuid not null,
  action_id uuid not null,
  confirmation_id uuid not null,
  auth_session_id uuid,
  client text not null check (octet_length(client) between 1 and 80),
  resource text not null check (octet_length(resource) between 1 and 240),
  disposition text not null check (disposition in ('recover','retry','continue','defer','reconcile_manifest','stop')),
  reason text not null check (reason ~ '^[A-Z0-9_]{1,80}$'),
  proposal jsonb not null,
  proposal_digest text not null check (proposal_digest ~ '^[0-9a-f]{64}$'),
  action jsonb not null,
  confirmation jsonb not null,
  owner_revision bigint not null,
  session_revision bigint,
  activity_revision bigint not null,
  activity_digest text not null check (activity_digest ~ '^[0-9a-f]{64}$'),
  affected_activity_ids uuid[] not null,
  affected_observation_ids uuid[] not null,
  recorded_at timestamptz not null default clock_timestamp(),
  primary key (learner_id,disposition_id),
  unique (learner_id,action_id),
  unique (learner_id,confirmation_id),
  foreign key (installation_id,learner_id,session_id)
    references ielts_p063_private.contexts (installation_id,owner_id,session_id)
);

create table ielts_p065_private.manifest_activity_bindings (
  learner_id uuid not null,
  manifest_id uuid not null,
  session_id uuid not null,
  initial_activity_revision bigint not null check (initial_activity_revision >= 0),
  initial_intake_revision bigint not null check (initial_intake_revision >= 0),
  initial_activity_digest text not null check (initial_activity_digest ~ '^[0-9a-f]{64}$'),
  created_at timestamptz not null default clock_timestamp(),
  primary key (learner_id,manifest_id),
  foreign key (learner_id,manifest_id)
    references ielts_p065_private.manifests (learner_id,manifest_id)
);

do $$
declare rel text;
begin
  foreach rel in array array['session_states','session_activities','activity_dispositions','manifest_activity_bindings']
  loop
    execute format('alter table ielts_p065_private.%I enable row level security', rel);
    execute format('alter table ielts_p065_private.%I force row level security', rel);
    if rel in ('session_states','session_activities') then
      execute format('create policy p065_owner on ielts_p065_private.%I to ielts_p065_executor
        using (ielts_p065_private.save_owner(learner_id) or ielts_p065_private.evidence_owner(learner_id))
        with check (ielts_p065_private.save_owner(learner_id) or ielts_p065_private.evidence_owner(learner_id))', rel);
    else
      execute format('create policy p065_owner on ielts_p065_private.%I to ielts_p065_executor
        using (ielts_p065_private.save_owner(learner_id)) with check (ielts_p065_private.save_owner(learner_id))', rel);
    end if;
    execute format('grant select, insert on ielts_p065_private.%I to ielts_p065_executor', rel);
  end loop;
end
$$;
grant update (activity_revision,intake_revision,updated_at) on ielts_p065_private.session_states to ielts_p065_executor;
grant update (state,observation_id,observed_at,event_id,disposition_id,disposition_reason,updated_at)
  on ielts_p065_private.session_activities to ielts_p065_executor;

create function ielts_p065_private.activity_digest(owner uuid, installation uuid, target_session uuid)
returns text language sql stable set search_path = pg_catalog, pg_temp as $$
  select ielts_p064_private.digest_v1(coalesce((
    select jsonb_agg(jsonb_build_object(
      'activity_id',a.activity_id,
      'action_id',a.action_id,
      'exercise_id',a.exercise_id,
      'kind',a.kind,
      'state',a.state,
      'observation_id',a.observation_id,
      'observed_at',a.observed_at,
      'event_id',a.event_id,
      'disposition_id',a.disposition_id
    ) order by a.activity_id)
    from ielts_p065_private.session_activities a
    where (a.learner_id,a.installation_id,a.session_id) = (owner,installation,target_session)
  ),'[]'::jsonb))
$$;

create function ielts_p065_private.open_activities(
  owner uuid, installation uuid, target_session uuid,
  required jsonb default '[]'::jsonb, include_validated boolean default true
)
returns jsonb language sql stable set search_path = pg_catalog, pg_temp as $$
  select coalesce(jsonb_agg(jsonb_build_object(
    'activity_id',a.activity_id,
    'action_id',a.action_id,
    'exercise_id',a.exercise_id,
    'kind',a.kind,
    'state',a.state,
    'observation_id',a.observation_id,
    'observed_at',a.observed_at,
    'event_id',a.event_id,
    'observed_in_db',exists (
      select from ielts_p065_private.observed o
      where (o.learner_id,o.installation_id,o.session_id,o.observation_id) =
        (owner,installation,target_session,coalesce(a.observation_id,a.action_id)))
  ) order by a.created_at,a.activity_id),'[]'::jsonb)
  from ielts_p065_private.session_activities a
  where (a.learner_id,a.installation_id,a.session_id) = (owner,installation,target_session)
    and (
      a.state in ('COORDINATED','PRESENTED','CAPTURE_PENDING','CAPTURE_UNCERTAIN','CAPTURED','UNSUPPORTED')
      or (include_validated and a.state = 'VALIDATED' and not (required ? coalesce(a.event_id::text,'')) and not exists (
        select from learner_private.learning_events e
        where (e.learner_id,e.session_id,e.event_id) = (owner,target_session,a.event_id)
      ))
    )
$$;

create function ielts_p065_private.deferred_activities(owner uuid, installation uuid, target_session uuid)
returns jsonb language sql stable set search_path = pg_catalog, pg_temp as $$
  select coalesce(jsonb_agg(jsonb_build_object(
    'id',a.activity_id,
    'action_id',a.action_id,
    'observation_id',a.observation_id,
    'kind',a.kind,
    'reason',coalesce(a.disposition_reason,'LEARNER_DEFERRED'),
    'required',false,
    'disposition_id',a.disposition_id
  ) order by a.created_at,a.activity_id),'[]'::jsonb)
  from ielts_p065_private.session_activities a
  where (a.learner_id,a.installation_id,a.session_id) = (owner,installation,target_session)
    and a.state = 'QUALIFIED_DEFERRED'
$$;

-- Upgrade path: backfill session_states, open R2 activity_fences/observed and manifest bindings.
insert into ielts_p065_private.session_states (learner_id,installation_id,session_id)
select distinct learner_id,installation_id,session_id from (
  select learner_id,installation_id,session_id from ielts_p065_private.activity_fences
  union
  select learner_id,installation_id,session_id from ielts_p065_private.observed
  union
  select m.learner_id,(g.scope->>'installation_id')::uuid,m.session_id
  from ielts_p065_private.manifests m join ielts_p064_private.grants g
    on (m.learner_id,m.manifest_id) = (g.learner_id,g.grant_id)
) s
on conflict do nothing;

insert into ielts_p065_private.session_activities (
  learner_id,installation_id,session_id,activity_id,action_id,kind,client,resource,auth_session_id,state,created_at,updated_at
)
select distinct on (f.learner_id,f.installation_id,f.session_id,f.action_id)
  f.learner_id,f.installation_id,f.session_id,f.action_id,f.action_id,f.kind,
  g.scope->>'client',g.scope->>'resource',(g.scope->>'auth_session_id')::uuid,
  case when o.observation_id is not null then
    case when a.observation_id is null then 'CAPTURED'
         when (a.record->>'eligible')::boolean then 'VALIDATED'
         else 'UNSUPPORTED' end
       when f.reconciled_at is not null then 'QUALIFIED_DEFERRED'
       when f.kind in ('submit','introduce','encounter','activity') then 'CAPTURE_PENDING'
       else 'COORDINATED' end,
  f.fenced_at,coalesce(f.reconciled_at,f.fenced_at)
from ielts_p065_private.activity_fences f
join ielts_p064_private.grants g on (f.learner_id,f.manifest_id) = (g.learner_id,g.grant_id)
left join ielts_p065_private.observed o
  on (o.learner_id,o.installation_id,o.session_id,o.observation_id) = (f.learner_id,f.installation_id,f.session_id,f.action_id)
left join ielts_p063_private.attestations a
  on (a.owner_id,a.installation_id,a.session_id,a.observation_id) = (f.learner_id,f.installation_id,f.session_id,f.action_id)
order by f.learner_id,f.installation_id,f.session_id,f.action_id,f.fenced_at
on conflict do nothing;

insert into ielts_p065_private.session_activities (
  learner_id,installation_id,session_id,activity_id,action_id,kind,client,resource,auth_session_id,
  state,observation_id,observed_at,event_id
)
select o.learner_id,o.installation_id,o.session_id,o.observation_id,o.observation_id,o.kind,
  e.client,e.resource,(a.record #>> '{observation,auth_session_id}')::uuid,
  case when a.observation_id is null then 'CAPTURED'
       when le.event_id is not null then 'ACCOUNTED'
       when (a.record->>'eligible')::boolean then 'VALIDATED'
       else 'UNSUPPORTED' end,
  o.observation_id,o.observed_at,a.event_id
from ielts_p065_private.observed o
join ielts_p064_private.enrollments e on (e.learner_id,e.installation_id) = (o.learner_id,o.installation_id)
left join ielts_p063_private.attestations a
  on (a.owner_id,a.installation_id,a.session_id,a.observation_id) = (o.learner_id,o.installation_id,o.session_id,o.observation_id)
left join learner_private.learning_events le on (le.learner_id,le.event_id) = (o.learner_id,a.event_id)
on conflict do nothing;

insert into ielts_p065_private.manifest_activity_bindings (
  learner_id,manifest_id,session_id,initial_activity_revision,initial_intake_revision,initial_activity_digest
)
select m.learner_id,m.manifest_id,m.session_id,coalesce(s.activity_revision,0),coalesce(s.intake_revision,0),
  ielts_p065_private.activity_digest(m.learner_id,(g.scope->>'installation_id')::uuid,m.session_id)
from ielts_p065_private.manifests m
join ielts_p064_private.grants g on (m.learner_id,m.manifest_id) = (g.learner_id,g.grant_id)
left join ielts_p065_private.session_states s
  on (s.learner_id,s.installation_id,s.session_id) = (m.learner_id,(g.scope->>'installation_id')::uuid,m.session_id)
on conflict do nothing;

grant ielts_p065_executor to postgres with inherit false, set true;
grant create on schema ielts_p065_private to ielts_p065_executor;
alter function ielts_p065_private.activity_digest(uuid,uuid,uuid) owner to ielts_p065_executor;
alter function ielts_p065_private.open_activities(uuid,uuid,uuid,jsonb,boolean) owner to ielts_p065_executor;
alter function ielts_p065_private.deferred_activities(uuid,uuid,uuid) owner to ielts_p065_executor;
set local role ielts_p065_executor;

create or replace function ielts_p065_private.serialize_capture()
returns trigger language plpgsql security definer set search_path = pg_catalog, pg_temp as $$
declare
  enr ielts_p064_private.enrollments;
  next_state text;
  obs_time timestamptz;
  obs_auth uuid;
begin
  if exists (select from ielts_p065_private.lab_owners l
       where (l.learner_id,l.installation_id) = (new.owner_id,new.installation_id)) then
    perform from learner_private.learner_profiles p where p.learner_id = new.owner_id for update;
    if not found or (exists (select from learner_private.study_sessions s
        where (s.learner_id,s.session_id) = (new.owner_id,new.session_id) and s.status = 'closed')
      and not exists (select from ielts_p063_private.attestations a
        where (a.installation_id,a.owner_id,a.session_id,a.observation_id,a.exercise_id,a.event_id,
               a.event_digest,a.evidence_digest) =
              (new.installation_id,new.owner_id,new.session_id,new.observation_id,new.exercise_id,new.event_id,
               new.event_digest,new.evidence_digest) and a.record::text = new.record::text)) then
      raise exception 'capture unavailable' using errcode = '42501';
    end if;
    next_state := case when coalesce((new.record->>'eligible')::boolean,false) then 'VALIDATED' else 'UNSUPPORTED' end;
    obs_time := (new.record #>> '{observation,observed_at}')::timestamptz;
    obs_auth := (new.record #>> '{observation,auth_session_id}')::uuid;
    insert into ielts_p065_private.session_states (learner_id,installation_id,session_id,activity_revision,intake_revision)
      values (new.owner_id,new.installation_id,new.session_id,1,1)
      on conflict (learner_id,installation_id,session_id) do update
      set activity_revision = ielts_p065_private.session_states.activity_revision + 1,
          intake_revision = ielts_p065_private.session_states.intake_revision + 1,
          updated_at = clock_timestamp();
    if exists (select from ielts_p065_private.session_activities a
        where (a.learner_id,a.installation_id,a.session_id,a.action_id) =
          (new.owner_id,new.installation_id,new.session_id,new.observation_id)) then
      update ielts_p065_private.session_activities a
        set state = case when a.state = 'ACCOUNTED' then 'ACCOUNTED' else next_state end,
            observation_id = coalesce(a.observation_id,new.observation_id),
            observed_at = coalesce(a.observed_at,obs_time),
            event_id = new.event_id,
            updated_at = clock_timestamp()
        where (a.learner_id,a.installation_id,a.session_id,a.action_id) =
          (new.owner_id,new.installation_id,new.session_id,new.observation_id);
    else
      select * into enr from ielts_p064_private.enrollments e
        where (e.learner_id,e.installation_id) = (new.owner_id,new.installation_id);
      if found and obs_auth is not null then
        insert into ielts_p065_private.session_activities (
          learner_id,installation_id,session_id,activity_id,action_id,exercise_id,kind,
          client,resource,auth_session_id,state,observation_id,observed_at,event_id
        ) values (
          new.owner_id,new.installation_id,new.session_id,new.observation_id,new.observation_id,
          new.exercise_id,coalesce(new.record #>> '{observation,action}','activity'),
          enr.client,enr.resource,obs_auth,next_state,new.observation_id,obs_time,new.event_id
        ) on conflict do nothing;
      end if;
    end if;
  end if;
  return new;
end
$$;

reset role;

create or replace function ielts_p065_private.report(
  owner uuid, manifest jsonb, prefix jsonb, checkpoint jsonb, revision bigint, pending jsonb, reason text
)
returns jsonb language sql stable set search_path = pg_catalog, pg_temp as $$
  with receipts as (
    select r from jsonb_array_elements(prefix) b cross join lateral jsonb_array_elements(b) r
  ), outcomes as (
    select r, e.event_type, e.observed_at, e.entry_key, h.outcome,
      case when h.event_id is not null then to_jsonb(h) - array['learner_id','event_id','entry_key']
           when e.event_type = 'ITEM_INTRODUCED' and e.payload->'schedule_requested' = 'true' then (
             select to_jsonb(initial.state) - array['learner_id','entry_key']
             from ielts_p03_private.p04_reduce(
               jsonb_populate_record(null::learner_private.vocabulary_state,
                 jsonb_build_object('policy_version',e.policy_version)),
               'not_assessed',e.local_date,false,false,e.committed_revision) initial
           ) end as srs
    from receipts join learner_private.learning_events e
      on (e.learner_id,e.event_id) = (owner,(r->>'event_id')::uuid)
    left join learner_private.review_history h on (h.learner_id,h.event_id) = (owner,e.event_id)
  ), deferred as (
    select coalesce(jsonb_agg(jsonb_build_object(
      'id',a.activity_id,'action_id',a.action_id,'observation_id',a.observation_id,
      'kind',a.kind,'reason',coalesce(a.disposition_reason,'LEARNER_DEFERRED'),
      'required',false,'disposition_id',a.disposition_id
    ) order by a.created_at,a.activity_id),'[]'::jsonb) as rows
    from ielts_p065_private.session_activities a
    where (a.learner_id,a.installation_id,a.session_id) =
      (owner,(manifest->>'installation_id')::uuid,(manifest->>'session_id')::uuid)
      and a.state = 'QUALIFIED_DEFERRED'
  ), open_acts as (
    select ielts_p065_private.open_activities(
      owner,(manifest->>'installation_id')::uuid,(manifest->>'session_id')::uuid,manifest->'required_event_ids'
    ) as rows
  ), status as (
    select case
      when reason = 'ENDED_WITHOUT_SAVE' then 'ENDED_WITHOUT_SAVE'
      when reason in ('REVISION_CHANGED','CHECKPOINT_CHANGED','EVENT_IDENTITY_CONFLICT','RECONCILED')
        then 'CONFLICT'
      when reason is null and manifest->>'mode' = 'session_end' then 'CLOSED_VERIFIED'
      when jsonb_array_length(prefix) > 0 and jsonb_array_length(prefix) < jsonb_array_length(manifest->'batches')
        then 'PARTIALLY_SAVED'
      when jsonb_array_length(prefix) = 0 and reason in ('GRANT_EXPIRED','GRANT_REVOKED','CONSENT_CHANGED')
        then 'NOT_SAVED'
      else 'PENDING' end as value
  )
  select jsonb_build_object('status',status.value,'code',coalesce(reason,'BATCHES_VERIFIED'),
    'session_id',manifest->'session_id','mode',manifest->'mode','owner_revision',revision,
    'checkpoint',checkpoint,'unfinished',ielts_p065_private.checkpoint_fields(checkpoint),
    'committed_chunks',jsonb_array_length(prefix),'total_chunks',jsonb_array_length(manifest->'batches'),
    'fully_saved',jsonb_array_length(prefix) = jsonb_array_length(manifest->'batches'),
    'prior_observations',coalesce((select jsonb_agg(to_jsonb(o) order by o.commit_sequence) from (
      select e.event_id,e.batch_id,e.commit_sequence,e.event_type,e.observed_at,e.entry_key
      from learner_private.learning_events e join learner_private.submission_batches b using (learner_id,batch_id)
      where (e.learner_id,e.session_id) = (owner,(manifest->>'session_id')::uuid)
        and e.event_type in ('ITEM_INTRODUCED','ITEM_REENCOUNTERED','ITEM_ASSESSED')
        and b.p03_request_events->(e.batch_position-1)->>'event_id' = e.event_id::text
        and e.payload_hash = sha256(convert_to((b.p03_request_events->(e.batch_position-1)->'payload')::text,'UTF8'))
        and not exists (select from receipts where r->>'event_id' = e.event_id::text)
      order by e.commit_sequence limit 20) o),'[]'),
    'receipts',prefix,'pending_observations',pending,'pending_activities',open_acts.rows,
    'excluded',(manifest->'pending') || deferred.rows,
    'next_chunk_digest',case when reason = 'NEXT_CHUNK_REQUIRED'
      then manifest->'batches'->jsonb_array_length(prefix)->>'digest' end,
    'pending_event_ids',coalesce((select jsonb_agg(id order by i)
      from jsonb_array_elements(manifest->'required_event_ids') with ordinality a(id,i)
      where not exists (select from receipts where r->'event_id' = id)),'[]'),
    'outcomes',coalesce((select jsonb_agg(jsonb_strip_nulls(jsonb_build_object(
      'event_id',r->'event_id','event_type',event_type,'entry_key',entry_key,'observed_at',observed_at,
      'outcome',outcome,'srs',srs)) order by (r->>'commit_sequence')::bigint) from outcomes),'[]'),
    'practice', coalesce((select jsonb_agg(to_jsonb(a)) from (
      select attempt_id,event_id,skill,assessment_status from learner_private.practice_attempts a
      where (a.learner_id,a.session_id) = (owner,(manifest->>'session_id')::uuid)
      order by a.attempt_id limit 20) a),'[]'),
    'errors', coalesce((select jsonb_agg(to_jsonb(o)) from (
      select error_id,event_id,group_id from learner_private.error_occurrences o
      where (o.learner_id,o.session_id) = (owner,(manifest->>'session_id')::uuid)
      order by o.error_id limit 20) o),'[]'),
    'curriculum', coalesce((select jsonb_agg(to_jsonb(c)) from (
      select e.event_id,e.event_type,e.payload->'status' as status
      from learner_private.learning_events e
      where (e.learner_id,e.session_id) = (owner,(manifest->>'session_id')::uuid)
        and e.event_type in ('TRACK_SELECTED','UNIT_PROGRESS_UPDATED','TOPIC_PROGRESS_UPDATED')
      order by e.commit_sequence limit 20) c),'[]'),
    'session_history_limit',20) from status, deferred, open_acts
$$;

create or replace function ielts_p065_private.verify_qualified_decision(
  scope jsonb,
  expected_kind text,
  session_id uuid,
  profile learner_private.learner_profiles,
  checkpoint jsonb,
  session_state ielts_p065_private.session_states,
  cur_digest text,
  body jsonb
)
returns jsonb language plpgsql stable set search_path = pg_catalog, pg_temp as $$
declare
  native_action jsonb := body->'action';
  confirmation jsonb := body->'confirmation';
  proposal jsonb := body->'proposal';
  prop_digest text;
  action_id uuid;
  confirmation_id uuid;
  action_time timestamptz;
  instant timestamptz := clock_timestamp();
begin
  if jsonb_typeof(native_action) is distinct from 'object'
     or jsonb_typeof(confirmation) is distinct from 'object'
     or jsonb_typeof(proposal) is distinct from 'object'
     or native_action - array['id','kind','observed_at','local_date','timezone','utc_offset_seconds'] <> '{}'
     or confirmation - array['id','decision','proposal_digest'] <> '{}' then
    return '{"ok":false,"status":"REJECTED","code":"INVALID_REQUEST"}'::jsonb;
  end if;
  action_id := (native_action->>'id')::uuid;
  confirmation_id := (confirmation->>'id')::uuid;
  action_time := (native_action->>'observed_at')::timestamptz;
  if action_id is null or confirmation_id is null or action_time is null
     or native_action->>'kind' is distinct from expected_kind
     or confirmation->>'decision' is distinct from 'approved' then
    return '{"ok":false,"status":"REJECTED","code":"CONFIRMATION_REQUIRED"}'::jsonb;
  end if;
  if coalesce(native_action->>'observed_at','') !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,6})?Z$'
     or action_time > instant or action_time <= instant - interval '5 minutes'
     or native_action->>'timezone' is distinct from profile.timezone
     or (native_action->>'local_date')::date is distinct from (action_time at time zone profile.timezone)::date
     or (native_action->>'utc_offset_seconds')::integer is distinct from extract(epoch from
       (action_time at time zone profile.timezone) - (action_time at time zone 'UTC'))::integer then
    return '{"ok":false,"status":"REJECTED","code":"ACTION_NOT_AUTHORIZED"}'::jsonb;
  end if;
  if confirmation->>'proposal_digest' is distinct from ielts_p064_private.digest_v1(proposal) then
    return '{"ok":false,"status":"REJECTED","code":"CONFIRMATION_MISMATCH"}'::jsonb;
  end if;
  prop_digest := confirmation->>'proposal_digest';
  if (proposal->>'owner_id',proposal->>'installation_id',proposal->>'resource',proposal->>'client',
      proposal->>'auth_session_id',proposal->>'session_id',proposal->>'action_id')
      is distinct from (scope->>'owner_id',scope->>'installation_id',scope->>'resource',scope->>'client',
        scope->>'auth_session_id',session_id::text,action_id::text) then
    return '{"ok":false,"status":"REJECTED","code":"SCOPE_MISMATCH"}'::jsonb;
  end if;
  return jsonb_build_object(
    'ok',true,'action_id',action_id,'confirmation_id',confirmation_id,'proposal_digest',prop_digest,
    'stale_revision',
      ((proposal->>'expected_owner_revision')::bigint is distinct from profile.revision
       or (proposal->>'expected_session_revision')::bigint is distinct from (checkpoint->>'revision')::bigint
       or (proposal->>'expected_activity_revision')::bigint is distinct from session_state.activity_revision
       or proposal->>'expected_activity_digest' is distinct from cur_digest),
    'expired',
      (proposal ? 'expires_at' and (
        (proposal->>'expires_at')::timestamptz is null
        or (proposal->>'expires_at')::timestamptz <= instant))
  );
end
$$;

alter function ielts_p065_private.verify_qualified_decision(jsonb,text,uuid,learner_private.learner_profiles,jsonb,ielts_p065_private.session_states,text,jsonb) owner to ielts_p065_executor;
set local role ielts_p065_executor;

create or replace function ielts_p065_private.request_v1(scope jsonb, operation text, body jsonb)
returns jsonb language plpgsql volatile security definer
set search_path = pg_catalog, pg_temp
set lock_timeout = '750ms'
set timezone = 'UTC'
as $$
#variable_conflict use_variable
<<request_scope>>
declare
  owner uuid := (scope->>'owner_id')::uuid;
  installation uuid := (scope->>'installation_id')::uuid;
  auth_id uuid := (scope->>'auth_session_id')::uuid;
  session_id uuid := (body->>'session_id')::uuid;
  manifest_id uuid := (body->>'manifest_id')::uuid;
  chunk integer := (body->>'chunk')::integer;
  profile learner_private.learner_profiles;
  grant_record ielts_p064_private.grants;
  progress_record ielts_p065_private.manifests;
  binding_record ielts_p065_private.manifest_activity_bindings;
  session_state ielts_p065_private.session_states;
  act_record ielts_p065_private.session_activities;
  disp_record ielts_p065_private.activity_dispositions;
  manifest jsonb;
  checkpoint jsonb;
  previous_checkpoint jsonb;
  pending jsonb;
  open_acts jsonb;
  deferred jsonb;
  prefix jsonb;
  reason text;
  cur_digest text;
  decision jsonb;
  act_id uuid;
  ex_id uuid;
  next_state text;
  disp_kind text;
  disp_reason text;
  disp_id uuid;
  req_acts uuid[];
  req_obs uuid[];
  act_acts uuid[];
  act_obs uuid[];
  row_count integer;
  completed integer;
  total integer;
  batch_id uuid;
  document jsonb;
  part jsonb;
  events jsonb;
  event jsonb;
  event_row learner_private.learning_events;
  position integer;
  event_offset integer;
  consent_version bigint;
  auto_save boolean;
  received timestamptz;
  response jsonb;
  stopped_at timestamptz;
  stored_event learner_private.learning_events;
  previous_manifest uuid;
  predecessor_progress jsonb;
begin
  if current_setting('transaction_isolation') <> 'read committed' or session_id is null
     or body is null or octet_length(body::text) > (case when operation = 'authorize' then 2097152 else 65536 end)
     or not ielts_p065_private.save_owner(owner)
     or scope - array['owner_id','installation_id','resource','client','auth_session_id','jwt_expiry'] <> '{}' then
    raise insufficient_privilege;
  end if;
  if body - (case operation
      when 'authorize' then array[
        'session_id','grant_id','action','confirmation','opening','manifest',
        'expected_activity_revision','expected_activity_digest'
      ]
      when 'activity' then array['session_id','id','kind','exercise_id']
      when 'present_activity' then array['session_id','id','kind','exercise_id']
      when 'reject_activity' then array['session_id','id','kind']
      when 'leave_activity' then array['session_id','id','exercise_id']
      when 'uncertain' then array['session_id','id']
      when 'observe' then array['session_id','id','observed_at','kind']
      when 'list' then array['session_id']
      when 'snapshot' then array['session_id']
      when 'stop' then array['session_id','action','confirmation','proposal']
      when 'reconcile_activity' then array['session_id','action','confirmation','proposal']
      when 'receipt' then array['session_id','event_id']
      when 'execute' then array['session_id','manifest_id','manifest_digest','chunk','chunk_digest']
      when 'reconcile' then array['session_id','manifest_id','manifest_digest','action','confirmation','proposal']
      else array['session_id','manifest_id','manifest_digest']
    end) <> '{}' then return '{"status":"NOT_SAVED","code":"INVALID_REQUEST"}'; end if;

  select * into profile from learner_private.learner_profiles p where p.learner_id = owner for update;
  if not found or not coalesce((scope->>'jwt_expiry')::bigint > extract(epoch from clock_timestamp()),false)
     or not exists (
       select from ielts_p064_private.enrollments e join ielts_p065_private.lab_owners l using (learner_id,installation_id)
       where (e.learner_id,e.installation_id,e.resource,e.client,e.save_login) =
         (owner,installation,scope->>'resource',scope->>'client',session_user))
     or not exists (select from auth.sessions a where (a.id,a.user_id) = (auth_id,owner)
       and a.oauth_client_id is null and (a.not_after is null or a.not_after > clock_timestamp())) then
    raise insufficient_privilege;
  end if;

  select to_jsonb(s) - 'learner_id' into checkpoint from learner_private.study_sessions s
    where (s.learner_id,s.session_id) = (owner,request_scope.session_id);

  if checkpoint is null and not exists (select from ielts_p063_private.contexts c
     where (c.owner_id,c.installation_id,c.session_id) = (owner,installation,request_scope.session_id)) then
    if operation in ('list','stop','activity','present_activity','reject_activity','leave_activity','uncertain','reconcile_activity') then
      raise insufficient_privilege;
    end if;
  end if;

  if exists (select from ielts_p063_private.contexts c
     where (c.owner_id,c.installation_id,c.session_id) = (owner,installation,request_scope.session_id)) then
    insert into ielts_p065_private.session_states (learner_id,installation_id,session_id)
      values (owner,installation,session_id) on conflict do nothing;
    select * into session_state from ielts_p065_private.session_states s
      where (s.learner_id,s.installation_id,s.session_id) = (owner,installation,request_scope.session_id);
  else
    session_state.activity_revision := 0;
    session_state.intake_revision := 0;
  end if;
  cur_digest := ielts_p065_private.activity_digest(owner,installation,session_id);
  open_acts := ielts_p065_private.open_activities(owner,installation,session_id,'[]'::jsonb,false);
  deferred := ielts_p065_private.deferred_activities(owner,installation,session_id);

  if operation = 'snapshot' then
    response := ielts_p064_private.request_v1(scope,'snapshot',body);
    if response->>'status' = 'OK' and exists (
        select from jsonb_array_elements(ielts_p065_private.unresolved(owner,installation,session_id,'[]')) o
        where o->>'event_id' is null) then
      return jsonb_build_object(
        'status','PENDING','reason','REQUIRED_EVIDENCE_PENDING','manifest',null,
        'owner_revision',profile.revision,'session_revision',checkpoint->'revision',
        'activity_revision',session_state.activity_revision,'activity_digest',cur_digest,
        'pending_activities',open_acts,'deferred_activities',deferred);
    end if;
    if response->>'status' = 'OK' and (
        jsonb_array_length(open_acts) > 0
        or exists (
          select from ielts_p065_private.activity_fences f
          join ielts_p065_private.manifests m using (learner_id,manifest_id)
          where (f.learner_id,f.installation_id,f.session_id) = (owner,installation,request_scope.session_id)
            and m.blocked_reason is null and f.reconciled_at is null)) then
      return jsonb_build_object(
        'status','PENDING','reason','ACTIVITY_RECONCILIATION_REQUIRED','manifest',null,
        'owner_revision',profile.revision,'session_revision',checkpoint->'revision',
        'activity_revision',session_state.activity_revision,'activity_digest',cur_digest,
        'pending_activities',open_acts,'deferred_activities',deferred);
    end if;
    return response || jsonb_build_object(
      'activity_revision',session_state.activity_revision,
      'intake_revision',session_state.intake_revision,
      'activity_digest',cur_digest,
      'pending_activities',open_acts,
      'deferred_activities',deferred
    );
  end if;

  if operation = 'authorize' then
    manifest_id := (body->>'grant_id')::uuid;
    if manifest_id is distinct from ielts_p065_private.uuid5((body #>> '{confirmation,id}')::uuid,
       'p06-4-grant-v1:' || (body #>> '{confirmation,proposal_digest}')) then
      return '{"status":"NOT_SAVED","code":"GRANT_IDENTITY_MISMATCH"}';
    end if;
    if body ? 'expected_activity_revision' and (
       (body->>'expected_activity_revision')::bigint is distinct from session_state.activity_revision
       or body->>'expected_activity_digest' is distinct from cur_digest) then
      return '{"status":"PENDING","code":"ACTIVITY_STATE_CHANGED"}';
    end if;
    select * into grant_record from ielts_p064_private.grants g
      where (g.learner_id,g.grant_id) = (owner,request_scope.manifest_id);
    if found then
      if grant_record.scope - 'jwt_expiry' is distinct from scope - 'jwt_expiry'
         or grant_record.action::text is distinct from (body->'action')::text
         or grant_record.confirmation::text is distinct from (body->'confirmation')::text
         or grant_record.manifest::text is distinct from (body->'manifest')::text then
        raise insufficient_privilege;
      end if;
    else
      response := ielts_p064_private.request_v1(scope,'issue',body - array['expected_activity_revision','expected_activity_digest']);
      if response->>'status' is distinct from 'AUTHORIZED_PENDING' then return response; end if;
    end if;
    if body #>> '{manifest,mode}' = 'session_end' and (
       not (body ? 'expected_activity_revision') or not (body ? 'expected_activity_digest')
       or (body->>'expected_activity_revision')::bigint is distinct from session_state.activity_revision
       or body->>'expected_activity_digest' is distinct from cur_digest) then
      raise exception using errcode = 'P0565', message = 'ACTIVITY_STATE_CHANGED';
    end if;
    response := ielts_p065_private.request_v1(scope,'register',jsonb_build_object(
      'session_id',session_id,'manifest_id',manifest_id,'manifest_digest',body #>> '{confirmation,proposal_digest}'));
    if response->>'status' is distinct from 'REGISTERED' then
      raise exception using errcode = 'P0565', message = coalesce(response->>'code','REGISTRATION_FAILED');
    end if;
    return response || jsonb_build_object('manifest_digest',body #>> '{confirmation,proposal_digest}',
      'version','p06-4-grant-v1');
  end if;

  if operation = 'activity' then
    act_id := (body->>'id')::uuid;
    ex_id := (body->>'exercise_id')::uuid;
    if checkpoint->>'status' = 'closed' or act_id is null
       or body->>'kind' not in ('begin_reading','begin_recall','hinted_recall','present','activity','submit','introduce','encounter')
       or (body->>'kind' in ('begin_reading','begin_recall','hinted_recall','present','submit','introduce','encounter') and ex_id is null) then
      raise insufficient_privilege;
    end if;
    select * into act_record from ielts_p065_private.session_activities a
      where (a.learner_id,a.installation_id,a.session_id,a.action_id) =
        (owner,installation,request_scope.session_id,act_id);
    if found then
      if act_record.kind is distinct from body->>'kind' or act_record.exercise_id is distinct from ex_id then
        raise insufficient_privilege;
      end if;
    else
      if body->>'kind' in ('submit','introduce','encounter') and not exists (
          select from ielts_p065_private.session_activities p
          where (p.learner_id,p.installation_id,p.session_id,p.exercise_id) =
            (owner,installation,request_scope.session_id,ex_id)
            and p.kind in ('begin_reading','begin_recall','hinted_recall','present')
            and p.state in ('COORDINATED','PRESENTED')) then
        raise insufficient_privilege;
      end if;
      next_state := case when body->>'kind' in ('submit','introduce','encounter','activity')
        then 'CAPTURE_PENDING' else 'COORDINATED' end;
      insert into ielts_p065_private.session_activities (
        learner_id,installation_id,session_id,activity_id,action_id,exercise_id,kind,
        client,resource,auth_session_id,state
      ) values (
        owner,installation,session_id,act_id,act_id,ex_id,body->>'kind',
        scope->>'client',scope->>'resource',auth_id,next_state
      );
      update ielts_p065_private.session_states s
        set activity_revision = s.activity_revision + 1, intake_revision = s.intake_revision + 1,
            updated_at = clock_timestamp()
        where (s.learner_id,s.installation_id,s.session_id) = (owner,installation,request_scope.session_id);
    end if;
    insert into ielts_p065_private.activity_fences (
      learner_id,installation_id,session_id,manifest_id,action_id,kind
    )
    select owner,installation,session_id,m.manifest_id,act_id,body->>'kind'
    from ielts_p065_private.manifests m
    join ielts_p064_private.grants g on (m.learner_id,m.manifest_id) = (g.learner_id,g.grant_id)
    where (m.learner_id,m.session_id) = (owner,request_scope.session_id)
      and g.scope->>'installation_id' = installation::text
      and g.manifest->>'mode' = 'session_end'
      and m.blocked_reason is null and g.revoked_at is null
      and (select count(*) from ielts_p065_private.progress p
        where (p.learner_id,p.manifest_id) = (m.learner_id,m.manifest_id)) < jsonb_array_length(g.manifest->'batches')
    on conflict do nothing;
    return '{"status":"OK"}';
  end if;

  if operation = 'present_activity' then
    act_id := (body->>'id')::uuid;
    ex_id := (body->>'exercise_id')::uuid;
    select * into act_record from ielts_p065_private.session_activities a
      where (a.learner_id,a.installation_id,a.session_id,a.action_id) =
        (owner,installation,request_scope.session_id,act_id);
    if not found or act_record.kind is distinct from body->>'kind' or act_record.exercise_id is distinct from ex_id then
      raise insufficient_privilege;
    end if;
    if act_record.state = 'COORDINATED' then
      update ielts_p065_private.session_activities a set state = 'PRESENTED', updated_at = clock_timestamp()
        where (a.learner_id,a.installation_id,a.session_id,a.activity_id) =
          (owner,installation,request_scope.session_id,act_record.activity_id);
      update ielts_p065_private.session_states s
        set activity_revision = s.activity_revision + 1, updated_at = clock_timestamp()
        where (s.learner_id,s.installation_id,s.session_id) = (owner,installation,request_scope.session_id);
    end if;
    return '{"status":"OK"}';
  end if;

  if operation = 'reject_activity' then
    act_id := (body->>'id')::uuid;
    select * into act_record from ielts_p065_private.session_activities a
      where (a.learner_id,a.installation_id,a.session_id,a.action_id) =
        (owner,installation,request_scope.session_id,act_id);
    if not found or act_record.kind is distinct from body->>'kind' then
      raise insufficient_privilege;
    end if;
    if act_record.state in ('COORDINATED','CAPTURE_PENDING') and not exists (
        select from ielts_p065_private.observed o
        where (o.learner_id,o.installation_id,o.session_id,o.observation_id) =
          (owner,installation,request_scope.session_id,act_id)) then
      update ielts_p065_private.session_activities a set state = 'REJECTED', updated_at = clock_timestamp()
        where (a.learner_id,a.installation_id,a.session_id,a.activity_id) =
          (owner,installation,request_scope.session_id,act_record.activity_id);
      update ielts_p065_private.activity_fences f set reconciled_at = clock_timestamp(), reconciled_by = act_id
        where (f.learner_id,f.installation_id,f.session_id,f.action_id) =
          (owner,installation,request_scope.session_id,act_id) and f.reconciled_at is null;
      update ielts_p065_private.session_states s
        set activity_revision = s.activity_revision + 1, updated_at = clock_timestamp()
        where (s.learner_id,s.installation_id,s.session_id) = (owner,installation,request_scope.session_id);
    end if;
    return '{"status":"OK"}';
  end if;

  if operation = 'leave_activity' then
    act_id := (body->>'id')::uuid;
    ex_id := (body->>'exercise_id')::uuid;
    if act_id is null or ex_id is null then raise insufficient_privilege; end if;
    select * into act_record from ielts_p065_private.session_activities a
      where (a.learner_id,a.installation_id,a.session_id,a.exercise_id) =
        (owner,installation,request_scope.session_id,ex_id)
        and a.kind in ('begin_reading','begin_recall','hinted_recall','present')
      limit 1;
    if found and act_record.state in ('COORDINATED','PRESENTED') and not exists (
        select from ielts_p065_private.session_activities sub
        where (sub.learner_id,sub.installation_id,sub.session_id,sub.exercise_id) =
          (owner,installation,request_scope.session_id,ex_id)
          and sub.kind in ('submit','introduce','encounter')
          and sub.state in ('CAPTURE_PENDING','CAPTURE_UNCERTAIN')) then
      update ielts_p065_private.session_activities a
        set state = 'ACCOUNTED', disposition_reason = 'LEFT_WITHOUT_SUBMISSION', updated_at = clock_timestamp()
        where (a.learner_id,a.installation_id,a.session_id,a.activity_id) =
          (owner,installation,request_scope.session_id,act_record.activity_id);
      update ielts_p065_private.session_states s
        set activity_revision = s.activity_revision + 1, intake_revision = s.intake_revision + 1,
            updated_at = clock_timestamp()
        where (s.learner_id,s.installation_id,s.session_id) = (owner,installation,request_scope.session_id);
    end if;
    return '{"status":"OK"}';
  end if;

  if operation = 'uncertain' then
    act_id := (body->>'id')::uuid;
    select * into act_record from ielts_p065_private.session_activities a
      where (a.learner_id,a.installation_id,a.session_id,a.action_id) =
        (owner,installation,request_scope.session_id,act_id);
    if not found then raise insufficient_privilege; end if;
    if act_record.state = 'CAPTURE_PENDING' then
      update ielts_p065_private.session_activities a set state = 'CAPTURE_UNCERTAIN', updated_at = clock_timestamp()
        where (a.learner_id,a.installation_id,a.session_id,a.activity_id) =
          (owner,installation,request_scope.session_id,act_record.activity_id);
      update ielts_p065_private.session_states s
        set activity_revision = s.activity_revision + 1, intake_revision = s.intake_revision + 1,
            updated_at = clock_timestamp()
        where (s.learner_id,s.installation_id,s.session_id) = (owner,installation,request_scope.session_id);
    end if;
    return '{"status":"OK"}';
  end if;

  if operation = 'observe' then
    act_id := (body->>'id')::uuid;
    if checkpoint->>'status' = 'closed' or body - array['session_id','id','observed_at','kind'] <> '{}'::jsonb
       or (body->>'observed_at')::timestamptz > clock_timestamp()
       or not isfinite((body->>'observed_at')::timestamptz) then raise insufficient_privilege; end if;
    insert into ielts_p065_private.observed values (owner,installation,session_id,act_id,
      (body->>'observed_at')::timestamptz,body->>'kind') on conflict do nothing;
    if not exists (select from ielts_p065_private.observed o
       where (o.learner_id,o.installation_id,o.session_id,o.observation_id,o.observed_at,o.kind) =
        (owner,installation,request_scope.session_id,act_id,
          (body->>'observed_at')::timestamptz,body->>'kind')) then raise insufficient_privilege; end if;
    select * into act_record from ielts_p065_private.session_activities a
      where (a.learner_id,a.installation_id,a.session_id,a.action_id) =
        (owner,installation,request_scope.session_id,act_id);
    if not found then
      insert into ielts_p065_private.session_activities (
        learner_id,installation_id,session_id,activity_id,action_id,kind,
        client,resource,auth_session_id,state,observation_id,observed_at
      ) values (
        owner,installation,session_id,act_id,act_id,body->>'kind',
        scope->>'client',scope->>'resource',auth_id,'CAPTURED',act_id,(body->>'observed_at')::timestamptz
      );
    else
      if act_record.state in ('CAPTURE_PENDING','CAPTURE_UNCERTAIN','COORDINATED') then
        update ielts_p065_private.session_activities a
          set state = 'CAPTURED', observation_id = act_id, observed_at = (body->>'observed_at')::timestamptz,
              updated_at = clock_timestamp()
          where (a.learner_id,a.installation_id,a.session_id,a.activity_id) =
            (owner,installation,request_scope.session_id,act_record.activity_id);
      end if;
      if act_record.kind in ('introduce','encounter') and act_record.exercise_id is not null then
        update ielts_p065_private.session_activities p
          set state = 'ACCOUNTED', disposition_reason = 'PRESENTATION_COMPLETED', updated_at = clock_timestamp()
          where (p.learner_id,p.installation_id,p.session_id,p.exercise_id) =
            (owner,installation,request_scope.session_id,act_record.exercise_id)
            and p.kind = 'present' and p.state in ('COORDINATED','PRESENTED');
      end if;
    end if;
    update ielts_p065_private.session_states s
      set activity_revision = s.activity_revision + 1, intake_revision = s.intake_revision + 1,
          updated_at = clock_timestamp()
      where (s.learner_id,s.installation_id,s.session_id) = (owner,installation,request_scope.session_id);
    return '{"status":"OK"}';
  end if;

  if operation = 'receipt' then
    select e.* into stored_event from learner_private.learning_events e
    join learner_private.submission_batches b using (learner_id,batch_id)
    where (e.learner_id,e.session_id,e.event_id) = (owner,request_scope.session_id,(body->>'event_id')::uuid)
      and b.p03_request_events->(e.batch_position-1)->>'event_id' = e.event_id::text
      and e.payload_hash = sha256(convert_to((b.p03_request_events->(e.batch_position-1)->'payload')::text,'UTF8'));
    if not found then return '{"status":"PENDING","code":"RECEIPT_UNAVAILABLE"}'; end if;
    return ielts_p03_private.receipt(stored_event,'COMMITTED') ||
      jsonb_build_object('policy_version',stored_event.policy_version,'batch_position',stored_event.batch_position);
  end if;

  if operation = 'reconcile_activity' then
    decision := ielts_p065_private.verify_qualified_decision(
      scope,'reconcile_activity',session_id,profile,checkpoint,session_state,cur_digest,body);
    if coalesce((decision->>'ok')::boolean,false) is not true then
      return jsonb_build_object('status',decision->>'status','code',decision->>'code');
    end if;
    disp_kind := body #>> '{proposal,disposition}';
    disp_reason := body #>> '{proposal,reason}';
    if coalesce(disp_kind,'') not in ('recover','retry','continue','defer')
       or coalesce(disp_reason,'') !~ '^[A-Z0-9_]{1,80}$'
       or (body->'proposal') - array[
         'version','owner_id','installation_id','resource','client','auth_session_id','session_id',
         'action_id','expected_owner_revision','expected_session_revision','expected_activity_revision',
         'expected_activity_digest','activity_ids','observation_ids','disposition','reason','expires_at'
       ] <> '{}'::jsonb
       or jsonb_typeof(body #> '{proposal,activity_ids}') is distinct from 'array'
       or jsonb_typeof(body #> '{proposal,observation_ids}') is distinct from 'array'
       or body #>> '{proposal,version}' is distinct from 'p06-5-activity-reconciliation-v1' then
      return '{"status":"REJECTED","code":"INVALID_PROPOSAL"}';
    end if;
    select coalesce(array_agg(v::uuid order by v::uuid),'{}') into req_acts
      from jsonb_array_elements_text(body #> '{proposal,activity_ids}') v;
    select coalesce(array_agg(v::uuid order by v::uuid),'{}') into req_obs
      from jsonb_array_elements_text(body #> '{proposal,observation_ids}') v;
    if coalesce(array_length(req_acts,1),0) = 0 then
      return '{"status":"REJECTED","code":"NO_ACTIVITIES_SELECTED"}';
    end if;
    select * into disp_record from ielts_p065_private.activity_dispositions d
      where d.learner_id = owner and (d.action_id = (decision->>'action_id')::uuid or d.confirmation_id = (decision->>'confirmation_id')::uuid);
    if found then
      if disp_record.action_id = (decision->>'action_id')::uuid
         and disp_record.confirmation_id = (decision->>'confirmation_id')::uuid
         and disp_record.proposal_digest = decision->>'proposal_digest' then
        return jsonb_build_object('status','OK','disposition',disp_record.disposition,'disposition_id',disp_record.disposition_id,
          'activity_revision',session_state.activity_revision);
      end if;
      return '{"status":"REJECTED","code":"CONFIRMATION_ALREADY_USED"}';
    end if;
    if coalesce((decision->>'stale_revision')::boolean,false) then
      return '{"status":"CONFLICT","code":"STATE_REVISION_CHANGED"}';
    end if;
    if coalesce((decision->>'expired')::boolean,false) then
      return '{"status":"REJECTED","code":"CONFIRMATION_EXPIRED"}';
    end if;

    if disp_kind = 'defer' and exists (
      select from ielts_p065_private.session_activities a
      where (a.learner_id,a.installation_id,a.session_id) = (owner,installation,request_scope.session_id)
        and a.activity_id = any(req_acts) and a.state = 'VALIDATED'
    ) then
      return '{"status":"REJECTED","code":"ELIGIBLE_EVIDENCE_NOT_DEFERRABLE"}';
    end if;

    select coalesce(array_agg(a.activity_id order by a.activity_id),'{}'),
           coalesce(array_agg(a.observation_id order by a.observation_id) filter (where a.observation_id is not null),'{}')
      into act_acts, act_obs
      from ielts_p065_private.session_activities a
      where (a.learner_id,a.installation_id,a.session_id) = (owner,installation,request_scope.session_id)
        and a.activity_id = any(req_acts)
        and a.state in ('COORDINATED','PRESENTED','CAPTURE_PENDING','CAPTURE_UNCERTAIN','CAPTURED','UNSUPPORTED');
    if act_acts is distinct from req_acts or act_obs is distinct from req_obs then
      return '{"status":"CONFLICT","code":"ACTIVITY_SET_MISMATCH"}';
    end if;

    if disp_kind = 'recover' then
      if exists (
        select from ielts_p065_private.session_activities a
        where (a.learner_id,a.installation_id,a.session_id) = (owner,installation,request_scope.session_id)
          and a.activity_id = any(req_acts)
          and not exists (
            select from ielts_p065_private.observed o
            where (o.learner_id,o.installation_id,o.session_id,o.observation_id) =
              (owner,installation,request_scope.session_id,coalesce(a.observation_id,a.action_id)))
      ) then
        return '{"status":"PENDING","code":"OBSERVATION_NOT_COMMITTED"}';
      end if;
      disp_id := ielts_p065_private.uuid5((decision->>'confirmation_id')::uuid,'p06-5-disp:' || (decision->>'proposal_digest'));
      insert into ielts_p065_private.activity_dispositions values (
        owner,installation,session_id,disp_id,(decision->>'action_id')::uuid,(decision->>'confirmation_id')::uuid,
        auth_id,scope->>'client',scope->>'resource',disp_kind,disp_reason,body->'proposal',decision->>'proposal_digest',
        body->'action',body->'confirmation',profile.revision,(checkpoint->>'revision')::bigint,
        session_state.activity_revision,cur_digest,req_acts,req_obs
      );
      update ielts_p065_private.session_activities a
        set state = case when exists (
              select from ielts_p063_private.attestations t
              where (t.owner_id,t.installation_id,t.session_id,t.observation_id) =
                (owner,installation,request_scope.session_id,a.action_id) and coalesce((t.record->>'eligible')::boolean,false)
            ) then 'VALIDATED'
            when exists (
              select from ielts_p063_private.attestations t
              where (t.owner_id,t.installation_id,t.session_id,t.observation_id) =
                (owner,installation,request_scope.session_id,a.action_id)
            ) then 'UNSUPPORTED'
            else 'CAPTURED' end,
            observation_id = o.observation_id, observed_at = o.observed_at,
            disposition_id = disp_id, disposition_reason = disp_reason, updated_at = clock_timestamp()
        from ielts_p065_private.observed o
        where (a.learner_id,a.installation_id,a.session_id) = (owner,installation,request_scope.session_id)
          and a.activity_id = any(req_acts)
          and (o.learner_id,o.installation_id,o.session_id,o.observation_id) =
            (owner,installation,request_scope.session_id,coalesce(a.observation_id,a.action_id));
    elsif disp_kind in ('retry','continue') then
      disp_id := ielts_p065_private.uuid5((decision->>'confirmation_id')::uuid,'p06-5-disp:' || (decision->>'proposal_digest'));
      insert into ielts_p065_private.activity_dispositions values (
        owner,installation,session_id,disp_id,(decision->>'action_id')::uuid,(decision->>'confirmation_id')::uuid,
        auth_id,scope->>'client',scope->>'resource',disp_kind,disp_reason,body->'proposal',decision->>'proposal_digest',
        body->'action',body->'confirmation',profile.revision,(checkpoint->>'revision')::bigint,
        session_state.activity_revision,cur_digest,req_acts,req_obs
      );
      update ielts_p065_private.session_activities a
        set disposition_id = disp_id, disposition_reason = disp_reason, updated_at = clock_timestamp()
        where (a.learner_id,a.installation_id,a.session_id) = (owner,installation,request_scope.session_id)
          and a.activity_id = any(req_acts);
    else
      -- Explicitly approved deferral preserves pending/unsupported/uncaptured records without deletion.
      disp_id := ielts_p065_private.uuid5((decision->>'confirmation_id')::uuid,'p06-5-disp:' || (decision->>'proposal_digest'));
      insert into ielts_p065_private.activity_dispositions values (
        owner,installation,session_id,disp_id,(decision->>'action_id')::uuid,(decision->>'confirmation_id')::uuid,
        auth_id,scope->>'client',scope->>'resource',disp_kind,disp_reason,body->'proposal',decision->>'proposal_digest',
        body->'action',body->'confirmation',profile.revision,(checkpoint->>'revision')::bigint,
        session_state.activity_revision,cur_digest,req_acts,req_obs
      );
      update ielts_p065_private.session_activities a
        set state = 'QUALIFIED_DEFERRED', disposition_id = disp_id, disposition_reason = disp_reason,
            updated_at = clock_timestamp()
        where (a.learner_id,a.installation_id,a.session_id) = (owner,installation,request_scope.session_id)
          and a.activity_id = any(req_acts);
      update ielts_p065_private.activity_fences f
        set reconciled_at = clock_timestamp(), reconciled_by = disp_id
        where (f.learner_id,f.installation_id,f.session_id) = (owner,installation,request_scope.session_id)
          and f.action_id in (
            select a.action_id from ielts_p065_private.session_activities a
            where (a.learner_id,a.installation_id,a.session_id) = (owner,installation,request_scope.session_id)
              and a.activity_id = any(req_acts))
          and f.reconciled_at is null;
    end if;
    update ielts_p065_private.session_states s
      set activity_revision = s.activity_revision + 1, intake_revision = s.intake_revision + 1,
          updated_at = clock_timestamp()
      where (s.learner_id,s.installation_id,s.session_id) = (owner,installation,request_scope.session_id)
      returning * into session_state;
    return jsonb_build_object('status','OK','disposition',disp_kind,'disposition_id',disp_id,
      'activity_revision',session_state.activity_revision,'activity_digest',ielts_p065_private.activity_digest(owner,installation,session_id));
  end if;

  if operation in ('list','stop') then
    if operation = 'stop' then
      decision := ielts_p065_private.verify_qualified_decision(
        scope,'stop',session_id,profile,checkpoint,session_state,cur_digest,body);
      if coalesce((decision->>'ok')::boolean,false) is not true then
        return jsonb_build_object('status',decision->>'status','code',decision->>'code');
      end if;
      if (body->'proposal') - array[
        'version','owner_id','installation_id','resource','client','auth_session_id','session_id',
        'action_id','expected_owner_revision','expected_session_revision','expected_activity_revision',
        'expected_activity_digest','disposition','expires_at'
      ] <> '{}'::jsonb
         or body #>> '{proposal,version}' is distinct from 'p06-5-stop-v1'
         or body #>> '{proposal,disposition}' is distinct from 'stop' then
        return '{"status":"REJECTED","code":"INVALID_PROPOSAL"}';
      end if;
      select * into disp_record from ielts_p065_private.activity_dispositions d
        where d.learner_id = owner and (d.action_id = (decision->>'action_id')::uuid or d.confirmation_id = (decision->>'confirmation_id')::uuid);
      if found then
        if not (disp_record.action_id = (decision->>'action_id')::uuid
           and disp_record.confirmation_id = (decision->>'confirmation_id')::uuid
           and disp_record.proposal_digest = decision->>'proposal_digest'
           and disp_record.disposition = 'stop') then
          return '{"status":"REJECTED","code":"CONFIRMATION_ALREADY_USED"}';
        end if;
      else
        if coalesce((decision->>'stale_revision')::boolean,false) then
          return '{"status":"CONFLICT","code":"STATE_REVISION_CHANGED"}';
        end if;
        if coalesce((decision->>'expired')::boolean,false) then
          return '{"status":"REJECTED","code":"CONFIRMATION_EXPIRED"}';
        end if;
      end if;
      insert into ielts_p065_private.stops (learner_id,installation_id,session_id,action_id)
        values (owner,installation,session_id,(decision->>'action_id')::uuid)
        on conflict do nothing returning stops.stopped_at into stopped_at;
      if found then
        disp_id := ielts_p065_private.uuid5((decision->>'confirmation_id')::uuid,'p06-5-stop:' || (decision->>'proposal_digest'));
        insert into ielts_p065_private.activity_dispositions values (
          owner,installation,session_id,disp_id,(decision->>'action_id')::uuid,(decision->>'confirmation_id')::uuid,
          auth_id,scope->>'client',scope->>'resource','stop','ENDED_WITHOUT_SAVE',body->'proposal',
          decision->>'proposal_digest',body->'action',body->'confirmation',profile.revision,
          (checkpoint->>'revision')::bigint,session_state.activity_revision,cur_digest,'{}','{}',stopped_at
        );
        update ielts_p064_private.grants g set revoked_at = stopped_at
        where g.learner_id = owner and g.manifest->>'session_id' = session_id::text
          and g.scope->>'installation_id' = installation::text and g.revoked_at is null;
        update ielts_p065_private.manifests m set blocked_reason = 'ENDED_WITHOUT_SAVE'
        from ielts_p064_private.grants g
        where (m.learner_id,m.manifest_id) = (g.learner_id,g.grant_id)
          and (m.learner_id,m.session_id) = (owner,request_scope.session_id)
          and g.scope->>'installation_id' = installation::text
          and (select count(*) from ielts_p065_private.progress p
            where (p.learner_id,p.manifest_id) = (m.learner_id,m.manifest_id)) < jsonb_array_length(g.manifest->'batches')
          and m.blocked_reason is null;
        -- D06 stop preserves unresolved session_activities and observed work intact.
      else
        select s.stopped_at into stopped_at from ielts_p065_private.stops s
        where (s.learner_id,s.installation_id,s.session_id,s.action_id) =
          (owner,installation,request_scope.session_id,(decision->>'action_id')::uuid);
        if not found then raise insufficient_privilege; end if;
      end if;
    end if;
    select coalesce(jsonb_agg(to_jsonb(s) order by s.registered_at desc,s.manifest_id), '[]') into response
      from (select m.manifest_id,g.manifest_digest,m.registered_at,g.manifest->>'mode' as mode
        from ielts_p065_private.manifests m join ielts_p064_private.grants g
          on (m.learner_id,m.manifest_id) = (g.learner_id,g.grant_id)
        where (m.learner_id,m.session_id) = (owner,request_scope.session_id)
          and g.scope->>'installation_id' = installation::text
          and (stopped_at is null or g.issued_at <= stopped_at)
        order by m.registered_at desc,m.manifest_id limit 21) s;
    return jsonb_build_object('status',case when operation = 'stop' then 'ENDED_WITHOUT_SAVE' else 'OK' end,
      'session_id',session_id,'owner_revision',profile.revision,'session_revision',checkpoint->'revision',
      'activity_revision',session_state.activity_revision,'activity_digest',cur_digest,
      'pending_activities',open_acts,'checkpoint',checkpoint,
      'save_mode',case when operation = 'stop' then 'no_save' end,
      'manifests',response,'incomplete',jsonb_array_length(response) = 21);
  end if;

  select * into grant_record from ielts_p064_private.grants g
    where (g.learner_id,g.grant_id) = (owner,request_scope.manifest_id)
      and g.manifest->>'session_id' = session_id::text
      and g.scope - array['jwt_expiry','auth_session_id'] = scope - array['jwt_expiry','auth_session_id'];
  if not found then raise insufficient_privilege; end if;
  manifest := grant_record.manifest;
  total := jsonb_array_length(manifest->'batches');
  if body->>'manifest_digest' is distinct from grant_record.manifest_digest
     or grant_record.manifest_digest is distinct from ielts_p064_private.digest_v1(manifest) then
    return '{"status":"NOT_SAVED","code":"EXACT_MANIFEST_REQUIRED"}';
  end if;
  select * into progress_record from ielts_p065_private.manifests m
    where (m.learner_id,m.manifest_id,m.session_id) = (owner,request_scope.manifest_id,request_scope.session_id);

  if operation = 'register' then
    if progress_record.manifest_id is not null then
      return jsonb_build_object('status','REGISTERED','manifest_id',manifest_id,'chunks',total);
    end if;
    response := ielts_p064_private.request_v1(scope,'check_submission',jsonb_build_object(
      'session_id',session_id,'grant_id',manifest_id,'manifest_digest',grant_record.manifest_digest,
      'document',manifest->'batches'->0->'document'));
    if response->>'status' is distinct from 'PENDING' then return response; end if;
    open_acts := ielts_p065_private.open_activities(owner,installation,session_id,manifest->'required_event_ids');
    if manifest - array['version','action_id','mode','operation','consent_basis','installation_id','resource',
         'owner_id','initial_owner_revision','session_id','initial_session_revision','session_status','policy',
         'consent_version','required_event_ids','evidence','batches','close_event_id','pending','unfinished'] <> '{}'
       or grant_record.action - array['id','kind','observed_at','local_date','timezone','utc_offset_seconds'] <> '{}'
       or grant_record.confirmation - array['id','decision','proposal_digest'] <> '{}'
       or jsonb_array_length(manifest->'pending') > 128
       or exists (select from jsonb_array_elements(manifest->'pending') p
         where p - array['id','reason','required'] <> '{}'
           or not coalesce(p->>'reason' ~ '^[A-Z0-9_]{1,80}$',false))
       or (select count(*) from jsonb_array_elements(manifest->'evidence') a where a->>'kind' = 'attestation') > 128
       or (manifest->>'mode' = 'auto' and not exists (
         select from ielts_p063_private.attestations a
         join jsonb_array_elements(manifest->'evidence') r on a.observation_id::text = r->>'id'
         where (a.installation_id,a.owner_id,a.session_id,a.observation_id::text) =
           (installation,owner,request_scope.session_id,manifest->>'action_id')
           and a.record #>> '{observation,observed_at}' = grant_record.action->>'observed_at'))
       or (manifest->>'mode' = 'session_end' and (
         ielts_p065_private.unresolved(owner,installation,session_id,manifest->'required_event_ids') <> '[]'
         or jsonb_array_length(open_acts) > 0
         or exists (
           select from ielts_p065_private.activity_fences f
           join ielts_p065_private.manifests m using (learner_id,manifest_id)
           where (f.learner_id,f.installation_id,f.session_id) = (owner,installation,request_scope.session_id)
             and m.blocked_reason is null and f.reconciled_at is null)
         or (manifest #>> '{unfinished,current_item}' is not null
           and coalesce(btrim(manifest #>> '{unfinished,next_action}'),'') = ''))) then
      return '{"status":"PENDING","code":"REQUIRED_EVIDENCE_OR_CHECKPOINT_PENDING"}';
    end if;
    position := 0;
    for part in select value from jsonb_array_elements(manifest->'batches') loop
      document := part->'document';
      if part - array['document','digest','policy'] <> '{}'
         or document->>'batch_id' is distinct from ielts_p065_private.uuid5(session_id,
         'p06-4-manifest-v1:' || ielts_p064_private.digest_v1(document->'events'))::text then
        return '{"status":"NOT_SAVED","code":"BATCH_IDENTITY_MISMATCH"}';
      end if;
      for event in select value from jsonb_array_elements(document->'events') loop
        if event - array['event_id','event_type','contract_version','policy_version','observed_at','local_date',
             'timezone','utc_offset_seconds','expected_revision','payload','session_id','source'] <> '{}'
           or jsonb_typeof(event->'expected_revision') is distinct from 'number'
           or (event->>'expected_revision')::numeric <> (event->>'expected_revision')::bigint
           or event->'contract_version' is distinct from '1'::jsonb
           or jsonb_typeof(event->'utc_offset_seconds') is distinct from 'number'
           or event->>'utc_offset_seconds' !~ '^-?[0-9]+$'
           or event->>'local_date' !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$'
           or (manifest->'evidence'->position) - array['event_id','kind','id',
               'event_digest','evidence_digest','depends_on'] <> '{}'
           or (event->>'event_type' in ('SESSION_OPENED','SESSION_PAUSED','SESSION_CLOSED') and (
             event ? 'source' or event->>'event_id' is distinct from ielts_p065_private.uuid5(session_id,
              'p06-4-manifest-v1:' || (event->>'event_type') || ':' ||
              (manifest->'evidence'->position->>'id'))::text)) then
          return '{"status":"NOT_SAVED","code":"EVENT_IDENTITY_MISMATCH"}';
        end if;
        if event->>'policy_version' = 'learning-policy-v1' and not exists (
          select from learner_private.source_refs source
          where source.learner_id = owner and ielts_p03_private.source_document(source) = event->'source') then
          return '{"status":"PENDING","code":"SOURCE_NOT_VERIFIED"}';
        end if;
        position := position + 1;
      end loop;
    end loop;
    select m.manifest_id into previous_manifest
    from ielts_p065_private.manifests m join ielts_p064_private.grants g
      on (m.learner_id,m.manifest_id) = (g.learner_id,g.grant_id)
    where (m.learner_id,m.session_id) = (owner,request_scope.session_id)
      and g.scope->>'installation_id' = installation::text
      and m.blocked_reason = 'RECONCILED' and exists (
        select from ielts_p065_private.progress p
        where (p.learner_id,p.manifest_id) = (m.learner_id,m.manifest_id))
    order by m.registered_at desc,m.manifest_id limit 1;
    if ielts_p065_private.previous_progress(owner,session_id,previous_manifest) is null then
      return '{"status":"PENDING","code":"PREVIOUS_RECEIPTS_UNVERIFIED"}';
    end if;
    insert into ielts_p065_private.manifests (learner_id,manifest_id,session_id,initial_checkpoint,previous_manifest_id)
      values (owner,manifest_id,session_id,checkpoint,previous_manifest);
    insert into ielts_p065_private.manifest_activity_bindings (
      learner_id,manifest_id,session_id,initial_activity_revision,initial_intake_revision,initial_activity_digest
    ) values (
      owner,manifest_id,session_id,session_state.activity_revision,session_state.intake_revision,cur_digest
    );
    return jsonb_build_object('status','REGISTERED','manifest_id',manifest_id,'chunks',total);
  end if;

  if progress_record.manifest_id is null then return '{"status":"PENDING","code":"MANIFEST_NOT_REGISTERED"}'; end if;
  select * into binding_record from ielts_p065_private.manifest_activity_bindings b
    where (b.learner_id,b.manifest_id) = (owner,request_scope.manifest_id);
  prefix := ielts_p065_private.verify_progress(owner,manifest_id,manifest);
  predecessor_progress := ielts_p065_private.previous_progress(owner,session_id,progress_record.previous_manifest_id);
  if prefix is null or predecessor_progress is null then
    return '{"status":"PENDING","code":"RECEIPT_VERIFICATION_FAILED"}';
  end if;
  completed := jsonb_array_length(prefix);
  pending := ielts_p065_private.unresolved(owner,installation,session_id,'[]');
  open_acts := ielts_p065_private.open_activities(owner,installation,session_id,manifest->'required_event_ids');

  if operation = 'reconcile' then
    decision := ielts_p065_private.verify_qualified_decision(
      scope,'reconcile',session_id,profile,checkpoint,session_state,cur_digest,body);
    if coalesce((decision->>'ok')::boolean,false) is not true then
      return jsonb_build_object('status',decision->>'status','code',decision->>'code');
    end if;
    if (body->'proposal') - array[
      'version','owner_id','installation_id','resource','client','auth_session_id','session_id',
      'manifest_id','manifest_digest','action_id','expected_owner_revision','expected_session_revision',
      'expected_activity_revision','expected_activity_digest','disposition','expires_at'
    ] <> '{}'::jsonb
       or body #>> '{proposal,version}' is distinct from 'p06-5-manifest-reconciliation-v1'
       or body #>> '{proposal,disposition}' is distinct from 'reconcile_manifest'
       or body #>> '{proposal,manifest_id}' is distinct from manifest_id::text
       or body #>> '{proposal,manifest_digest}' is distinct from grant_record.manifest_digest then
      return '{"status":"REJECTED","code":"INVALID_PROPOSAL"}';
    end if;
    select * into disp_record from ielts_p065_private.activity_dispositions d
      where d.learner_id = owner and (d.action_id = (decision->>'action_id')::uuid or d.confirmation_id = (decision->>'confirmation_id')::uuid);
    if found then
      if not (disp_record.action_id = (decision->>'action_id')::uuid
         and disp_record.confirmation_id = (decision->>'confirmation_id')::uuid
         and disp_record.proposal_digest = decision->>'proposal_digest'
         and disp_record.disposition = 'reconcile_manifest') then
        return '{"status":"REJECTED","code":"CONFIRMATION_ALREADY_USED"}';
      end if;
    else
      if coalesce((decision->>'stale_revision')::boolean,false) then
        return '{"status":"CONFLICT","code":"STATE_REVISION_CHANGED"}';
      end if;
      if coalesce((decision->>'expired')::boolean,false) then
        return '{"status":"REJECTED","code":"CONFIRMATION_EXPIRED"}';
      end if;
      if completed < total then
      disp_id := ielts_p065_private.uuid5((decision->>'confirmation_id')::uuid,'p06-5-reconcile:' || (decision->>'proposal_digest'));
      insert into ielts_p065_private.activity_dispositions values (
        owner,installation,session_id,disp_id,(decision->>'action_id')::uuid,(decision->>'confirmation_id')::uuid,
        auth_id,scope->>'client',scope->>'resource','reconcile_manifest','RECONCILED',body->'proposal',
        decision->>'proposal_digest',body->'action',body->'confirmation',profile.revision,
        (checkpoint->>'revision')::bigint,session_state.activity_revision,cur_digest,'{}','{}'
      );
      update ielts_p064_private.grants g set revoked_at = clock_timestamp()
        where (g.learner_id,g.grant_id) = (owner,request_scope.manifest_id) and g.revoked_at is null;
      update ielts_p065_private.manifests m set blocked_reason = 'RECONCILED', reconciled_by = (decision->>'action_id')::uuid
        where (m.learner_id,m.manifest_id) = (owner,request_scope.manifest_id) and m.reconciled_by is null;
      -- Manifest retirement never resolves or erases session_activities or open activity fences.
      progress_record.blocked_reason := 'RECONCILED';
      end if;
    end if;
  end if;

  if operation = 'execute' then
    if chunk is null or chunk < 0 or chunk >= total or body->>'chunk_digest'
         is distinct from manifest->'batches'->chunk->>'digest' then
      return '{"status":"NOT_SAVED","code":"EXACT_CHUNK_REQUIRED"}';
    end if;
    if chunk < completed then
      return jsonb_build_object('status','ALREADY_COMMITTED','chunk',chunk,'receipts',prefix->chunk);
    end if;
    if chunk <> completed then return '{"status":"PENDING","code":"PREDECESSOR_REQUIRED"}'; end if;
  elsif operation not in ('read','reconcile') then
    raise insufficient_privilege;
  end if;

  select c.version,c.enabled into consent_version,auto_save from ielts_p064_private.consent c
    where c.learner_id = owner order by c.version desc limit 1;
  reason := case
    when progress_record.blocked_reason is not null then progress_record.blocked_reason
    when grant_record.revoked_at is not null then 'GRANT_REVOKED'
    when grant_record.expires_at <= clock_timestamp() then 'GRANT_EXPIRED'
    when coalesce(consent_version,0) <> (manifest->>'consent_version')::bigint
      or (manifest->>'mode' = 'auto' and not coalesce(auto_save,false)) then 'CONSENT_CHANGED'
    when grant_record.scope->>'auth_session_id' <> auth_id::text then 'FRESH_AUTHORIZATION_REQUIRED' end;
  if completed = total then
    if manifest->>'mode' in ('session_end','pause_save') then
      event := manifest->'batches'->-1->'document'->'events'->-1;
      if checkpoint is null or checkpoint->>'session_id' is distinct from session_id::text
         or checkpoint->'revision' is distinct from (prefix->-1->-1->'committed_revision')
         or checkpoint->>'status' is distinct from
           (case when manifest->>'mode' = 'session_end' then 'closed' else 'paused' end)
         or ielts_p065_private.checkpoint_fields(checkpoint) is distinct from event->'payload'
         or (manifest->>'mode' = 'session_end' and (
           (checkpoint->>'closed_at')::timestamptz is distinct from (event->>'observed_at')::timestamptz
           or pending <> '[]' or jsonb_array_length(open_acts) > 0)) then
        reason := 'SESSION_READBACK_MISMATCH';
      else
        reason := null;
      end if;
    else
      reason := 'OBSERVATIONS_VERIFIED';
    end if;
  else
    document := manifest->'batches'->completed->'document';
    events := document->'events';
    if completed = 0 then
      previous_checkpoint := progress_record.initial_checkpoint;
    else
      select p.checkpoint into previous_checkpoint from ielts_p065_private.progress p
        where (p.learner_id,p.manifest_id,p.chunk) = (owner,request_scope.manifest_id,completed-1);
    end if;
    if reason is null and profile.revision <> (events->0->>'expected_revision')::bigint then
      reason := 'REVISION_CHANGED';
    end if;
    if reason is null and checkpoint::text is distinct from previous_checkpoint::text then
      reason := 'CHECKPOINT_CHANGED';
    end if;
    if reason is null and (exists (select from learner_private.submission_batches b
        where (b.learner_id,b.batch_id) = (owner,(document->>'batch_id')::uuid)) or exists (
        select from learner_private.learning_events l join jsonb_array_elements(events) j
          on l.event_id = (j->>'event_id')::uuid where l.learner_id = owner)) then
      reason := 'EVENT_IDENTITY_CONFLICT';
    end if;
    if operation = 'execute' and reason in ('REVISION_CHANGED','CHECKPOINT_CHANGED','EVENT_IDENTITY_CONFLICT') then
      update ielts_p065_private.manifests m set blocked_reason = reason
        where (m.learner_id,m.manifest_id) = (owner,request_scope.manifest_id);
    end if;
    if reason is null and manifest->>'mode' = 'session_end' then
      if ielts_p065_private.unresolved(owner,installation,session_id,manifest->'required_event_ids') <> '[]' then
        reason := 'REQUIRED_EVIDENCE_PENDING';
      elsif jsonb_array_length(open_acts) > 0
         or (binding_record.manifest_id is not null
             and binding_record.initial_intake_revision is distinct from session_state.intake_revision)
         or exists (
           select from ielts_p065_private.activity_fences f
           where (f.learner_id,f.manifest_id) = (owner,request_scope.manifest_id) and f.reconciled_at is null) then
        reason := 'ACTIVITY_RECONCILIATION_REQUIRED';
      end if;
    end if;
  end if;
  if operation <> 'execute' or reason is not null then
    return ielts_p065_private.report(owner,manifest,prefix,checkpoint,profile.revision,pending,
      coalesce(reason,case when completed < total then 'NEXT_CHUNK_REQUIRED' end))
      || jsonb_build_object('reconciled_predecessors',predecessor_progress);
  end if;

  event := events->-1;
  if event->>'event_type' = 'SESSION_CLOSED' and (
      manifest->>'mode' <> 'session_end' or chunk <> total-1
      or event->>'event_id' is distinct from manifest->>'close_event_id'
      or checkpoint->>'status' not in ('active','paused') or checkpoint is null
      or event->'payload' is distinct from ielts_p065_private.checkpoint_fields(checkpoint)
      or ielts_p065_private.unresolved(owner,installation,session_id,
         jsonb_build_array(event->>'event_id')) <> '[]'
      or jsonb_array_length(open_acts) > 0
      or (binding_record.manifest_id is not null
          and binding_record.initial_intake_revision is distinct from session_state.intake_revision)
      or exists (
        select from ielts_p065_private.activity_fences f
        where (f.learner_id,f.manifest_id) = (owner,request_scope.manifest_id) and f.reconciled_at is null)) then
    return ielts_p065_private.report(owner,manifest,prefix,checkpoint,profile.revision,pending,'FINAL_CLOSURE_INCOMPLETE');
  end if;
  if profile.revision > 0 and not exists (
    select from learner_private.learning_events l join learner_private.submission_batches b using (learner_id,batch_id)
    where l.learner_id = owner and l.commit_sequence = profile.revision and b.p03_request_events is not null
  ) then return '{"status":"NOT_SAVED","code":"HISTORY_NOT_SUPPORTED"}'; end if;

  batch_id := (document->>'batch_id')::uuid;
  row_count := jsonb_array_length(events);
  event_offset := (events->0->>'expected_revision')::bigint - (manifest->>'initial_owner_revision')::bigint;
  received := clock_timestamp();
  if grant_record.expires_at <= received or (scope->>'jwt_expiry')::bigint <= extract(epoch from received) then
    return ielts_p065_private.report(owner,manifest,prefix,checkpoint,profile.revision,pending,'GRANT_EXPIRED');
  end if;
  begin
    set constraints all deferred;
    insert into learner_private.submission_batches (learner_id,batch_id,event_count,received_at,p03_request_events)
      values (owner,batch_id,row_count,received,events);
    for event, position in select value,ordinality from jsonb_array_elements(events) with ordinality loop
      event_row := ielts_p03_private.make_event(owner,batch_id,position,event,received,
        (manifest->>'consent_version')::bigint);
      event_row.consent_basis := (manifest->>'consent_basis')::learner_private.consent_basis;
      if event_row.observed_at > received or event_row.timezone is distinct from profile.timezone
         or event_row.utc_offset_seconds is distinct from extract(epoch from
           (event_row.observed_at at time zone event_row.timezone) - (event_row.observed_at at time zone 'UTC')) then
        raise exception 'INVALID_OBSERVATION_TIME' using errcode = 'P0301';
      end if;
      if event_row.policy_version = 'learning-policy-v1' then
        perform ielts_p065_private.bridge(owner,installation,session_id,event,
          manifest->'evidence'->(event_offset+position-1));
        update ielts_p065_private.session_activities a
          set state = 'ACCOUNTED', updated_at = clock_timestamp()
          where (a.learner_id,a.installation_id,a.session_id) = (owner,installation,request_scope.session_id)
            and a.event_id = event_row.event_id;
        update ielts_p065_private.session_states s
          set activity_revision = s.activity_revision + 1, updated_at = clock_timestamp()
          where (s.learner_id,s.installation_id,s.session_id) = (owner,installation,request_scope.session_id);
      end if;
      perform ielts_p03_private.project_versioned(event_row,event,true);
    end loop;
    update learner_private.learner_profiles p set revision = profile.revision + row_count
      where p.learner_id = owner;
    response := ielts_p065_private.receipts(owner,manifest,chunk);
    if response is null then raise exception 'RECEIPT_VERIFICATION_FAILED' using errcode = 'P0301'; end if;
    select to_jsonb(s) - 'learner_id' into checkpoint from learner_private.study_sessions s
      where (s.learner_id,s.session_id) = (owner,request_scope.session_id);
    insert into ielts_p065_private.progress
      values (owner,manifest_id,chunk,batch_id,checkpoint,sha256(convert_to(response::text,'UTF8')));
    set constraints all immediate;
  exception
    when sqlstate 'P0301' or sqlstate 'P0302' or integrity_constraint_violation or data_exception then
      return jsonb_build_object('status',case when completed = 0 then 'NOT_SAVED' else 'PARTIALLY_SAVED' end,
        'code','BATCH_ROLLED_BACK','chunk',chunk,'event_position',position);
  end;
  return jsonb_build_object('status','COMMITTED','chunk',chunk,'receipts',response);
exception
  when sqlstate 'P0565' then return jsonb_build_object('status','PENDING','code',sqlerrm);
  when insufficient_privilege then return '{"status":"DENIED"}';
  when lock_not_available or serialization_failure or deadlock_detected then
    return '{"status":"PENDING","code":"VERIFY_BEFORE_RETRY"}';
  when data_exception or integrity_constraint_violation then return '{"status":"NOT_SAVED","code":"INVALID_REQUEST"}';
  when others then return '{"status":"PENDING","code":"STATE_UNAVAILABLE"}';
end
$$;

revoke all on function ielts_p065_private.activity_digest(uuid,uuid,uuid) from public, anon, authenticated, service_role, ielts_p064_save;
revoke all on function ielts_p065_private.open_activities(uuid,uuid,uuid,jsonb,boolean) from public, anon, authenticated, service_role, ielts_p064_save;
revoke all on function ielts_p065_private.deferred_activities(uuid,uuid,uuid) from public, anon, authenticated, service_role, ielts_p064_save;
revoke all on function ielts_p065_private.verify_qualified_decision(jsonb,text,uuid,learner_private.learner_profiles,jsonb,ielts_p065_private.session_states,text,jsonb) from public, anon, authenticated, service_role, ielts_p064_save;
revoke all on function ielts_p065_private.serialize_capture() from public, anon, authenticated, service_role, ielts_p064_save;
revoke all on function ielts_p065_private.request_v1(jsonb,text,jsonb) from public, anon, authenticated, service_role, ielts_p064_save;
grant execute on function ielts_p065_private.request_v1(jsonb,text,jsonb) to ielts_p064_save;
reset role;
revoke all on all tables in schema ielts_p065_private from public, anon, authenticated, service_role, ielts_p064_save;
revoke all on function ielts_p065_private.report(uuid,jsonb,jsonb,jsonb,bigint,jsonb,text) from public, anon, authenticated, service_role, ielts_p064_save;
grant execute on function ielts_p065_private.report(uuid,jsonb,jsonb,jsonb,bigint,jsonb,text) to ielts_p065_executor;
revoke create on schema ielts_p065_private from ielts_p065_executor;
revoke ielts_p065_executor from postgres;
