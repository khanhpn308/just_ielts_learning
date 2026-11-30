-- Provisioning an owner requires an isolated lab bootstrap. The migration enables no owner.
create role ielts_p065_executor nologin noinherit nobypassrls;
create schema ielts_p065_private;
revoke all on schema ielts_p065_private from public, anon, authenticated, service_role;
grant usage on schema ielts_p065_private to ielts_p065_executor, ielts_p064_save;
grant usage on schema learner_private, ielts_p03_private, ielts_p04_private,
  ielts_p063_private, ielts_p064_private, extensions to ielts_p065_executor;

create table ielts_p065_private.lab_owners (
  learner_id uuid primary key references ielts_p064_private.enrollments,
  installation_id uuid not null
);
create table ielts_p065_private.manifests (
  learner_id uuid not null,
  manifest_id uuid not null,
  session_id uuid not null,
  initial_checkpoint jsonb,
  previous_manifest_id uuid check (previous_manifest_id <> manifest_id),
  reconciled_by uuid,
  registered_at timestamptz not null default clock_timestamp(),
  blocked_reason text check (blocked_reason in ('REVISION_CHANGED','CHECKPOINT_CHANGED',
    'EVENT_IDENTITY_CONFLICT','RECONCILED','ENDED_WITHOUT_SAVE')),
  primary key (learner_id,manifest_id),
  foreign key (learner_id,manifest_id) references ielts_p064_private.grants (learner_id,grant_id),
  foreign key (learner_id,previous_manifest_id) references ielts_p065_private.manifests (learner_id,manifest_id)
);
create index p065_session_manifests on ielts_p065_private.manifests
  (learner_id,session_id,registered_at desc,manifest_id);
create table ielts_p065_private.progress (
  learner_id uuid not null,
  manifest_id uuid not null,
  chunk integer not null check (chunk between 0 and 129),
  batch_id uuid not null,
  checkpoint jsonb,
  receipt_digest bytea not null check (octet_length(receipt_digest) = 32),
  primary key (learner_id,manifest_id,chunk),
  unique (learner_id,batch_id),
  foreign key (learner_id,manifest_id) references ielts_p065_private.manifests,
  foreign key (learner_id,batch_id) references learner_private.submission_batches
);
-- Only metadata from the trusted learner channel is retained for unsupported work.
create table ielts_p065_private.observed (
  learner_id uuid not null,
  installation_id uuid not null,
  session_id uuid not null,
  observation_id uuid not null,
  observed_at timestamptz not null,
  kind text not null check (kind in ('submit','introduce','encounter','activity')),
  primary key (learner_id,installation_id,session_id,observation_id),
  foreign key (installation_id,learner_id,session_id)
    references ielts_p063_private.contexts (installation_id,owner_id,session_id)
);

create table ielts_p065_private.stops (
  learner_id uuid not null,
  installation_id uuid not null,
  session_id uuid not null,
  action_id uuid not null,
  stopped_at timestamptz not null default clock_timestamp(),
  primary key (learner_id,installation_id,action_id)
);
-- Durable activity fence blocking pre-existing incomplete closure plans across restarts.
create table ielts_p065_private.activity_fences (
  learner_id uuid not null,
  installation_id uuid not null,
  session_id uuid not null,
  manifest_id uuid not null,
  action_id uuid not null,
  kind text not null check (kind in (
    'begin_reading','begin_recall','hinted_recall','present','activity','submit','introduce','encounter'
  )),
  fenced_at timestamptz not null default clock_timestamp(),
  reconciled_at timestamptz,
  reconciled_by uuid,
  primary key (learner_id,manifest_id,action_id,kind),
  foreign key (learner_id,manifest_id) references ielts_p065_private.manifests (learner_id,manifest_id),
  foreign key (installation_id,learner_id,session_id)
    references ielts_p063_private.contexts (installation_id,owner_id,session_id)
);
create index p065_open_activity_fences on ielts_p065_private.activity_fences
  (learner_id,installation_id,session_id,manifest_id) where reconciled_at is null;

grant select on ielts_p064_private.enrollments to ielts_p065_executor;
create policy p065_enrollment on ielts_p064_private.enrollments for select to ielts_p065_executor
  using (true);
grant select on ielts_p063_private.contexts to ielts_p065_executor;
create policy p065_context on ielts_p063_private.contexts for select to ielts_p065_executor
  using (true);
grant select on ielts_p065_private.lab_owners to ielts_p065_executor;
alter table ielts_p065_private.lab_owners enable row level security;
alter table ielts_p065_private.lab_owners force row level security;
create policy p065_lab_owners on ielts_p065_private.lab_owners for select to ielts_p065_executor using (true);

create function ielts_p065_private.save_owner(target uuid)
returns boolean language sql stable set search_path = pg_catalog, pg_temp as $$
  select exists (select from ielts_p064_private.enrollments e
    join ielts_p065_private.lab_owners l using (learner_id,installation_id)
    where e.learner_id = target and e.save_login = session_user)
$$;
create function ielts_p065_private.evidence_owner(target uuid)
returns boolean language sql stable set search_path = pg_catalog, pg_temp as $$
  select exists (select from ielts_p063_private.contexts c
    join ielts_p065_private.lab_owners l on (l.learner_id,l.installation_id) = (c.owner_id,c.installation_id)
    where c.owner_id = target and c.ingress = session_user)
$$;

do $$
declare rel text;
begin
  foreach rel in array array['manifests','progress','observed','stops','activity_fences']
  loop
    execute format('alter table ielts_p065_private.%I enable row level security', rel);
    execute format('alter table ielts_p065_private.%I force row level security', rel);
    execute format('create policy p065_owner on ielts_p065_private.%I to ielts_p065_executor
      using (ielts_p065_private.save_owner(learner_id)) with check (ielts_p065_private.save_owner(learner_id))', rel);
    execute format('grant select, insert on ielts_p065_private.%I to ielts_p065_executor', rel);
  end loop;
  foreach rel in array array['learner_profiles','submission_batches','learning_events','study_sessions',
    'source_refs','track_state','learning_items','item_sources','vocabulary_state','review_history',
    'practice_attempts','attempt_items','error_occurrences','unit_progress','topic_progress']
  loop
    execute format('grant select on learner_private.%I to ielts_p065_executor', rel);
    execute format('create policy p065_read on learner_private.%I for select to ielts_p065_executor
      using (ielts_p065_private.save_owner(learner_id))', rel);
  end loop;
  foreach rel in array array['submission_batches','learning_events','study_sessions','learning_items',
    'item_sources','vocabulary_state','review_history']
  loop
    execute format('grant insert on learner_private.%I to ielts_p065_executor', rel);
    execute format('create policy p065_insert on learner_private.%I for insert to ielts_p065_executor
      with check (ielts_p065_private.save_owner(learner_id))', rel);
  end loop;
  foreach rel in array array['learner_profiles','study_sessions','vocabulary_state']
  loop
    execute format('create policy p065_update on learner_private.%I for update to ielts_p065_executor
      using (ielts_p065_private.save_owner(learner_id)) with check (ielts_p065_private.save_owner(learner_id))', rel);
  end loop;
end
$$;
grant update (blocked_reason,reconciled_by) on ielts_p065_private.manifests to ielts_p065_executor;
grant update (reconciled_at,reconciled_by) on ielts_p065_private.activity_fences to ielts_p065_executor;
grant select on learner_private.policy_versions to ielts_p065_executor;
grant update (revision) on learner_private.learner_profiles to ielts_p065_executor;
grant update (status,current_item,attempted_scope,observed_outcomes,next_action,closed_at,duration_seconds,revision)
  on learner_private.study_sessions to ielts_p065_executor;
grant update (level,review_stage,last_outcome,last_review_date,next_review_date,review_count,lapse_count,
  last_advanced_date,revision) on learner_private.vocabulary_state to ielts_p065_executor;
create policy p065_capture_read on learner_private.learner_profiles for select to ielts_p065_executor
  using (ielts_p065_private.evidence_owner(learner_id));
create policy p065_capture_lock on learner_private.learner_profiles for update to ielts_p065_executor
  using (ielts_p065_private.evidence_owner(learner_id)) with check (false);
create policy p065_capture_session on learner_private.study_sessions for select to ielts_p065_executor
  using (ielts_p065_private.evidence_owner(learner_id));

grant select on ielts_p03_private.synthetic_source_scopes to ielts_p065_executor;
create policy p065_source_scope on ielts_p03_private.synthetic_source_scopes for select to ielts_p065_executor
  using (ielts_p065_private.save_owner(learner_id));
grant select, insert on ielts_p04_private.p04_observations to ielts_p065_executor;
create policy p065_proof on ielts_p04_private.p04_observations to ielts_p065_executor
  using (ielts_p065_private.save_owner(learner_id)) with check (ielts_p065_private.save_owner(learner_id));
grant select on ielts_p063_private.attestations to ielts_p065_executor;
create policy p065_attestation on ielts_p063_private.attestations for select to ielts_p065_executor
  using (ielts_p065_private.save_owner(owner_id) or ielts_p065_private.evidence_owner(owner_id));
grant select on ielts_p064_private.grants, ielts_p064_private.consent to ielts_p065_executor;
grant update (revoked_at) on ielts_p064_private.grants to ielts_p065_executor;
create policy p065_grant on ielts_p064_private.grants to ielts_p065_executor
  using (ielts_p065_private.save_owner(learner_id)) with check (ielts_p065_private.save_owner(learner_id));
create policy p065_consent on ielts_p064_private.consent for select to ielts_p065_executor
  using (ielts_p065_private.save_owner(learner_id));
grant execute on function ielts_p03_private.lock_consent_owner(),
  ielts_p03_private.source_document(learner_private.source_refs),
  ielts_p03_private.receipt(learner_private.learning_events,text),
  ielts_p03_private.make_event(uuid,uuid,integer,jsonb,timestamptz,bigint),
  ielts_p03_private.project_v1(learner_private.learning_events),
  ielts_p03_private.append_event(learner_private.learning_events),
  ielts_p03_private.resolve_reducer(text,smallint),
  ielts_p03_private.project_versioned(learner_private.learning_events,jsonb,boolean),
  ielts_p03_private.project_p04(learner_private.learning_events,jsonb,boolean),
  ielts_p03_private.p04_reduce(learner_private.vocabulary_state,learner_private.outcome,date,boolean,boolean,bigint),
  learner_private.valid_payload_v1(learner_private.event_kind,jsonb), learner_private.escape_key_part(text),
  ielts_p064_private.compact_v1(jsonb), ielts_p064_private.digest_v1(jsonb) to ielts_p065_executor;
grant ielts_p064_authority to postgres with inherit false, set true;
set local role ielts_p064_authority;
grant execute on function ielts_p064_private.request_v1(jsonb,text,jsonb) to ielts_p065_executor;
reset role;
revoke ielts_p064_authority from postgres;

create function ielts_p065_private.serialize_capture()
returns trigger language plpgsql security definer set search_path = pg_catalog, pg_temp as $$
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
  end if;
  return new;
end
$$;
create trigger p065_serialize_capture before insert on ielts_p063_private.attestations
  for each row execute function ielts_p065_private.serialize_capture();

create function ielts_p065_private.uuid5(namespace uuid, label text)
returns uuid language sql immutable strict set search_path = pg_catalog, pg_temp as $$
  select encode(substring(set_byte(set_byte(h, 6, (get_byte(h, 6) & 15) | 80),
    8, (get_byte(h, 8) & 63) | 128) from 1 for 16), 'hex')::uuid
  from extensions.digest(uuid_send(namespace) || convert_to(label, 'UTF8'), 'sha1') h
$$;

create function ielts_p065_private.checkpoint_fields(checkpoint jsonb)
returns jsonb language sql immutable set search_path = pg_catalog, pg_temp as $$
  select jsonb_build_object('current_item',checkpoint->'current_item', 'next_action',checkpoint->'next_action',
    'attempted_scope',checkpoint->'attempted_scope', 'observed_outcomes',checkpoint->'observed_outcomes')
$$;

create function ielts_p065_private.unresolved(owner uuid, installation uuid, session_id uuid, required jsonb)
returns jsonb language sql stable set search_path = pg_catalog, pg_temp as $$
  with captures as (
    select o.observation_id,o.observed_at, a.event_id
    from ielts_p065_private.observed o
    left join ielts_p063_private.attestations a
      on (a.installation_id,a.owner_id,a.session_id,a.observation_id) =
         (o.installation_id,o.learner_id,o.session_id,o.observation_id)
    where (o.installation_id,o.learner_id,o.session_id) = (installation,owner,unresolved.session_id)
    union
    select a.observation_id,(a.record #>> '{event,observed_at}')::timestamptz,a.event_id
    from ielts_p063_private.attestations a
    where (a.installation_id,a.owner_id,a.session_id) = (installation,owner,unresolved.session_id)
  ), missing as (
    select c.observation_id,c.observed_at,c.event_id
    from captures c
    where c.event_id is null or (not (required ? c.event_id::text) and not exists (
      select from learner_private.learning_events e
      join learner_private.submission_batches b using (learner_id,batch_id)
      join ielts_p063_private.attestations a on (a.installation_id,a.owner_id,a.event_id) =
        (installation,e.learner_id,e.event_id)
      where (e.learner_id,e.session_id,e.event_id) = (owner,unresolved.session_id,c.event_id)
        and (b.p03_request_events->(e.batch_position-1))::text = (a.record->'event')::text
        and e.payload_hash = sha256(convert_to((a.record #> '{event,payload}')::text,'UTF8'))))
    order by c.observed_at,c.observation_id limit 129
  )
  select coalesce(jsonb_agg(jsonb_build_object('observation_id',observation_id,'observed_at',observed_at,
    'event_id',event_id,'reason',case when event_id is null then 'EVIDENCE_PENDING' else 'UNCOMMITTED_OBSERVATION' end)
    order by observed_at,observation_id),'[]') from missing
$$;

-- PostgreSQL reconstructs both the P01 receipt and its canonical event from the stored request.
create function ielts_p065_private.receipts(owner uuid, manifest jsonb, chunk integer)
returns jsonb language plpgsql stable set search_path = pg_catalog, pg_temp as $$
declare
  document jsonb := manifest->'batches'->chunk->'document';
  batch learner_private.submission_batches;
  stored learner_private.learning_events;
  expected learner_private.learning_events;
  event jsonb;
  position integer;
  verified jsonb := '[]';
begin
  select * into batch from learner_private.submission_batches b
    where (b.learner_id,b.batch_id) = (owner,(document->>'batch_id')::uuid);
  if not found or batch.p03_request_events::text is distinct from (document->'events')::text
     or batch.event_count <> jsonb_array_length(document->'events')
     or (select count(*) from learner_private.learning_events l
          where (l.learner_id,l.batch_id) = (owner,batch.batch_id)) <> batch.event_count then
    return null;
  end if;
  for event, position in select value,ordinality from jsonb_array_elements(document->'events') with ordinality loop
    select * into stored from learner_private.learning_events e
      where (e.learner_id,e.event_id) = (owner,(event->>'event_id')::uuid);
    if not found then return null; end if;
    expected := ielts_p03_private.make_event(owner,batch.batch_id,position,event,batch.received_at,
      (manifest->>'consent_version')::bigint);
    expected.consent_basis := (manifest->>'consent_basis')::learner_private.consent_basis;
    if to_jsonb(expected) is distinct from to_jsonb(stored) then return null; end if;
    verified := verified || jsonb_build_array(
      (ielts_p03_private.receipt(stored,'COMMITTED') - 'status') ||
      jsonb_build_object('batch_position',position,'policy_version',stored.policy_version));
  end loop;
  return verified;
end
$$;

create function ielts_p065_private.verify_progress(owner uuid, manifest_id uuid, manifest jsonb)
returns jsonb language plpgsql stable set search_path = pg_catalog, pg_temp as $$
declare
  step ielts_p065_private.progress;
  verified jsonb;
  prefix jsonb := '[]';
  position integer := 0;
begin
  for step in select * from ielts_p065_private.progress p
      where (p.learner_id,p.manifest_id) = (owner,verify_progress.manifest_id) order by p.chunk loop
    if step.chunk <> position or step.batch_id::text is distinct from
       manifest->'batches'->position->'document'->>'batch_id' then return null; end if;
    verified := ielts_p065_private.receipts(owner,manifest,position);
    if verified is null or step.receipt_digest <> sha256(convert_to(verified::text,'UTF8')) then return null; end if;
    prefix := prefix || jsonb_build_array(verified);
    position := position + 1;
  end loop;
  return prefix;
end
$$;

-- A replacement verifies the retired committed prefix without duplicating its receipts.
create function ielts_p065_private.previous_progress(owner uuid, session_id uuid, previous uuid)
returns jsonb language plpgsql stable set search_path = pg_catalog, pg_temp as $$
declare
  plan record;
  prefix jsonb;
  related jsonb := '[]';
begin
  while previous is not null loop
    if jsonb_array_length(related) >= 20 then return null; end if;
    select m.previous_manifest_id,g.manifest into plan
    from ielts_p065_private.manifests m join ielts_p064_private.grants g
      on (m.learner_id,m.manifest_id) = (g.learner_id,g.grant_id)
    where (m.learner_id,m.session_id,m.manifest_id) = (owner,previous_progress.session_id,previous)
      and m.blocked_reason = 'RECONCILED';
    if not found then return null; end if;
    prefix := ielts_p065_private.verify_progress(owner,previous,plan.manifest);
    if prefix is null or prefix = '[]' then return null; end if;
    related := related || jsonb_build_array(jsonb_build_object(
      'manifest_id',previous,'committed_chunks',jsonb_array_length(prefix)));
    previous := plan.previous_manifest_id;
  end loop;
  return related;
end
$$;

-- The P04 projector consumes its original proof row shape. Copy only fields established by the exact P06.3 proof.
create function ielts_p065_private.bridge(owner uuid, installation uuid, session_id uuid, event jsonb, reference jsonb)
returns void language plpgsql set search_path = pg_catalog, pg_temp as $$
declare
  proof ielts_p063_private.attestations;
  assessment boolean := event->>'event_type' = 'ITEM_ASSESSED';
begin
  select * into proof from ielts_p063_private.attestations a
    where (a.owner_id,a.installation_id,a.session_id,a.event_id) =
      (owner,installation,bridge.session_id,(event->>'event_id')::uuid);
  if not found or proof.observation_id::text is distinct from reference->>'id'
     or proof.event_digest is distinct from reference->>'event_digest'
     or proof.evidence_digest is distinct from reference->>'evidence_digest'
     or proof.event_digest <> encode(sha256(convert_to(event::text,'UTF8')),'hex')
     or proof.evidence_digest <> encode(sha256(convert_to(proof.record::text,'UTF8')),'hex')
     or (proof.record->'event')::text is distinct from event::text
     or (not (event->>'event_type' = 'ITEM_INTRODUCED') and
         proof.record->>'introduction_event_id' is distinct from reference->>'depends_on') then
    raise exception 'EVIDENCE_MISMATCH' using errcode = 'P0301';
  end if;
  insert into ielts_p04_private.p04_observations values (owner,proof.observation_id,proof.event_id,
    (proof.record->>'introduction_event_id')::uuid,event,(proof.record->>'eligible')::boolean,
    assessment, assessment and proof.record #>> '{observation,mode}' = 'independent',
    case when assessment then (event #>> '{payload,outcome}')::learner_private.outcome end, false);
end
$$;

create function ielts_p065_private.report(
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
    'receipts',prefix,'pending_observations',pending,'excluded',manifest->'pending',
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
    'session_history_limit',20) from status
$$;

create function ielts_p065_private.request_v1(scope jsonb, operation text, body jsonb)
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
  manifest jsonb;
  checkpoint jsonb;
  previous_checkpoint jsonb;
  pending jsonb;
  prefix jsonb;
  reason text;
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
     or body is null or octet_length(body::text) > (case when operation = 'authorize' then 2097152 else 40960 end)
     or not ielts_p065_private.save_owner(owner)
     or scope - array['owner_id','installation_id','resource','client','auth_session_id','jwt_expiry'] <> '{}' then
    raise insufficient_privilege;
  end if;
  if body - (case operation
      when 'authorize' then array['session_id','grant_id','action','confirmation','opening','manifest']
      when 'activity' then array['session_id','id','kind']
      when 'observe' then array['session_id','id','observed_at','kind']
      when 'list' then array['session_id']
      when 'snapshot' then array['session_id']
      when 'stop' then array['session_id','action_id']
      when 'receipt' then array['session_id','event_id']
      when 'execute' then array['session_id','manifest_id','manifest_digest','chunk','chunk_digest']
      when 'reconcile' then array['session_id','manifest_id','manifest_digest','action_id']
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

  if operation = 'snapshot' then
    response := ielts_p064_private.request_v1(scope,'snapshot',body);
    if response->>'status' = 'OK' and exists (
        select from jsonb_array_elements(ielts_p065_private.unresolved(owner,installation,session_id,'[]')) o
        where o->>'event_id' is null) then
      return '{"status":"PENDING","reason":"REQUIRED_EVIDENCE_PENDING","manifest":null}';
    end if;
    if response->>'status' = 'OK' and exists (
        select from ielts_p065_private.activity_fences f
        join ielts_p065_private.manifests m using (learner_id,manifest_id)
        where (f.learner_id,f.installation_id,f.session_id) = (owner,installation,request_scope.session_id)
          and m.blocked_reason is null and f.reconciled_at is null) then
      return '{"status":"PENDING","reason":"ACTIVITY_RECONCILIATION_REQUIRED","manifest":null}';
    end if;
    return response;
  end if;
  if operation = 'authorize' then
    manifest_id := (body->>'grant_id')::uuid;
    if manifest_id is distinct from ielts_p065_private.uuid5((body #>> '{confirmation,id}')::uuid,
       'p06-4-grant-v1:' || (body #>> '{confirmation,proposal_digest}')) then
      return '{"status":"NOT_SAVED","code":"GRANT_IDENTITY_MISMATCH"}';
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
      response := ielts_p064_private.request_v1(scope,'issue',body);
      if response->>'status' is distinct from 'AUTHORIZED_PENDING' then return response; end if;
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
    if checkpoint->>'status' = 'closed' or body - array['session_id','id','kind'] <> '{}'::jsonb
       or (checkpoint is null and not exists (select from ielts_p063_private.contexts c
         where (c.owner_id,c.installation_id,c.session_id) = (owner,installation,request_scope.session_id)))
       or (body->>'id')::uuid is null or body->>'kind' not in (
         'begin_reading','begin_recall','hinted_recall','present','activity','submit','introduce','encounter'
       ) then
      raise insufficient_privilege;
    end if;
    if exists (
      select from ielts_p065_private.activity_fences f
      where (f.learner_id,f.installation_id,f.session_id,f.action_id) =
        (owner,installation,request_scope.session_id,(body->>'id')::uuid)
        and f.kind is distinct from body->>'kind'
    ) then
      raise insufficient_privilege;
    end if;
    insert into ielts_p065_private.activity_fences (
      learner_id,installation_id,session_id,manifest_id,action_id,kind
    )
    select owner,installation,session_id,m.manifest_id,(body->>'id')::uuid,body->>'kind'
    from ielts_p065_private.manifests m
    join ielts_p064_private.grants g on (m.learner_id,m.manifest_id) = (g.learner_id,g.grant_id)
    where (m.learner_id,m.session_id) = (owner,request_scope.session_id)
      and g.scope->>'installation_id' = installation::text
      and g.manifest->>'mode' = 'session_end'
      and m.blocked_reason is null
      and g.revoked_at is null
      and (select count(*) from ielts_p065_private.progress p
        where (p.learner_id,p.manifest_id) = (m.learner_id,m.manifest_id)) < jsonb_array_length(g.manifest->'batches')
    on conflict do nothing;
    return '{"status":"OK"}';
  end if;
  if operation = 'observe' then
    if checkpoint->>'status' = 'closed' or body - array['session_id','id','observed_at','kind'] <> '{}'::jsonb
       or (body->>'observed_at')::timestamptz > clock_timestamp()
       or not isfinite((body->>'observed_at')::timestamptz) then raise insufficient_privilege; end if;
    insert into ielts_p065_private.observed values (owner,installation,session_id,(body->>'id')::uuid,
      (body->>'observed_at')::timestamptz,body->>'kind') on conflict do nothing;
    if not exists (select from ielts_p065_private.observed o
       where (o.learner_id,o.installation_id,o.session_id,o.observation_id,o.observed_at,o.kind) =
        (owner,installation,request_scope.session_id,(body->>'id')::uuid,
          (body->>'observed_at')::timestamptz,body->>'kind')) then raise insufficient_privilege; end if;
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
  if operation in ('list','stop') then
    if checkpoint is null and not exists (select from ielts_p063_private.contexts c
       where (c.owner_id,c.installation_id,c.session_id) = (owner,installation,request_scope.session_id)) then
      raise insufficient_privilege;
    end if;
    if operation = 'stop' then
      if (body->>'action_id')::uuid is null then raise insufficient_privilege; end if;
      insert into ielts_p065_private.stops (learner_id,installation_id,session_id,action_id)
        values (owner,installation,session_id,(body->>'action_id')::uuid)
        on conflict do nothing returning stops.stopped_at into stopped_at;
      if found then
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
        update ielts_p065_private.activity_fences f set reconciled_at = stopped_at,
            reconciled_by = (body->>'action_id')::uuid
          where (f.learner_id,f.installation_id,f.session_id) = (owner,installation,request_scope.session_id)
            and f.reconciled_at is null;
      else
        select s.stopped_at into stopped_at from ielts_p065_private.stops s
        where (s.learner_id,s.installation_id,s.session_id,s.action_id) =
          (owner,installation,request_scope.session_id,(body->>'action_id')::uuid);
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
      'session_id',session_id,'owner_revision',profile.revision,'checkpoint',checkpoint,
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
    return jsonb_build_object('status','REGISTERED','manifest_id',manifest_id,'chunks',total);
  end if;

  if progress_record.manifest_id is null then return '{"status":"PENDING","code":"MANIFEST_NOT_REGISTERED"}'; end if;
  prefix := ielts_p065_private.verify_progress(owner,manifest_id,manifest);
  predecessor_progress := ielts_p065_private.previous_progress(owner,session_id,progress_record.previous_manifest_id);
  if prefix is null or predecessor_progress is null then
    return '{"status":"PENDING","code":"RECEIPT_VERIFICATION_FAILED"}';
  end if;
  completed := jsonb_array_length(prefix);
  pending := ielts_p065_private.unresolved(owner,installation,session_id,'[]');
  if operation = 'reconcile' then
    if (body->>'action_id')::uuid is null then raise insufficient_privilege; end if;
    if completed < total then
      update ielts_p064_private.grants g set revoked_at = clock_timestamp()
        where (g.learner_id,g.grant_id) = (owner,request_scope.manifest_id) and g.revoked_at is null;
      update ielts_p065_private.manifests m set blocked_reason = 'RECONCILED', reconciled_by = (body->>'action_id')::uuid
        where (m.learner_id,m.manifest_id) = (owner,request_scope.manifest_id) and m.reconciled_by is null;
      update ielts_p065_private.activity_fences f set reconciled_at = clock_timestamp(),
          reconciled_by = (body->>'action_id')::uuid
        where (f.learner_id,f.manifest_id) = (owner,request_scope.manifest_id) and f.reconciled_at is null;
      progress_record.blocked_reason := 'RECONCILED';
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
         or (manifest->>'mode' = 'session_end' and
           ((checkpoint->>'closed_at')::timestamptz is distinct from (event->>'observed_at')::timestamptz
            or pending <> '[]')) then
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
      elsif exists (
        select from ielts_p065_private.activity_fences f
        where (f.learner_id,f.manifest_id) = (owner,request_scope.manifest_id) and f.reconciled_at is null
      ) then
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

revoke all on all tables in schema ielts_p065_private from public, anon, authenticated, service_role, ielts_p064_save;
revoke all on all functions in schema ielts_p065_private from public, anon, authenticated, service_role, ielts_p064_save;
grant execute on all functions in schema ielts_p065_private to ielts_p065_executor;
grant ielts_p065_executor to postgres with inherit false, set true;
grant create on schema ielts_p065_private to ielts_p065_executor;
alter function ielts_p065_private.request_v1(jsonb,text,jsonb) owner to ielts_p065_executor;
alter function ielts_p065_private.serialize_capture() owner to ielts_p065_executor;
set local role ielts_p065_executor;
grant execute on function ielts_p065_private.request_v1(jsonb,text,jsonb) to ielts_p064_save;
reset role;
revoke create on schema ielts_p065_private from ielts_p065_executor;
revoke ielts_p065_executor from postgres;
