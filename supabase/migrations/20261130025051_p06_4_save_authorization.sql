-- P06.4 installs a private preparation authority. Only the disposable lab provisions access.
create role ielts_p064_authority nologin noinherit nobypassrls;
create role ielts_p064_save nologin noinherit nobypassrls;
create role ielts_p064_settings nologin noinherit nobypassrls;
create schema ielts_p064_private;
revoke all on schema ielts_p064_private from public, anon, authenticated, service_role;
grant usage on schema ielts_p064_private to ielts_p064_authority, ielts_p064_save, ielts_p064_settings, ielts_p03_writer;
grant usage on schema learner_private, ielts_p063_private to ielts_p064_authority;
grant execute on function learner_private.valid_payload_v1(learner_private.event_kind,jsonb) to ielts_p064_authority;

create table ielts_p064_private.enrollments (
  learner_id uuid primary key references learner_private.learner_profiles,
  installation_id uuid not null,
  resource text not null check (octet_length(resource) between 1 and 240),
  client text not null check (octet_length(client) between 1 and 80),
  save_login name not null,
  settings_login name not null check (settings_login <> save_login)
);
create trigger p064_serialize_enrollment before insert or update or delete on ielts_p064_private.enrollments
  for each row execute function ielts_p03_private.lock_consent_owner();

create table ielts_p064_private.consent (
  learner_id uuid not null references ielts_p064_private.enrollments,
  version bigint not null check (version > 0),
  action_id uuid not null,
  auth_session_id uuid not null,
  enabled boolean not null,
  recorded_at timestamptz not null default clock_timestamp(),
  primary key (learner_id, version),
  unique (learner_id, action_id)
);
create table ielts_p064_private.grants (
  learner_id uuid not null references ielts_p064_private.enrollments,
  grant_id uuid not null,
  scope jsonb not null,
  action jsonb not null,
  confirmation jsonb not null,
  manifest jsonb not null,
  manifest_digest text not null,
  issued_at timestamptz not null,
  expires_at timestamptz not null,
  revoked_at timestamptz,
  primary key (learner_id, grant_id)
);
create unique index p064_grant_action on ielts_p064_private.grants (learner_id, (action->>'id'));
create unique index p064_grant_confirmation on ielts_p064_private.grants (learner_id, (confirmation->>'id'));

alter table ielts_p064_private.enrollments enable row level security;
alter table ielts_p064_private.enrollments force row level security;
create policy p064_lookup_enrollment on ielts_p064_private.enrollments for select to ielts_p064_authority using (true);
grant select on ielts_p064_private.enrollments to ielts_p064_authority;

create function ielts_p064_private.scoped_owner(owner uuid)
returns boolean language sql stable set search_path = pg_catalog, pg_temp as $$
  select exists (select from ielts_p064_private.enrollments e
    where e.learner_id = owner and session_user in (e.save_login, e.settings_login))
$$;

alter table ielts_p064_private.grants enable row level security;
alter table ielts_p064_private.grants force row level security;
alter table ielts_p064_private.consent enable row level security;
alter table ielts_p064_private.consent force row level security;
create policy p064_private_grant on ielts_p064_private.grants to ielts_p064_authority
  using (ielts_p064_private.scoped_owner(learner_id)) with check (ielts_p064_private.scoped_owner(learner_id));
create policy p064_private_consent on ielts_p064_private.consent to ielts_p064_authority
  using (ielts_p064_private.scoped_owner(learner_id)) with check (ielts_p064_private.scoped_owner(learner_id));
revoke all on all tables in schema ielts_p064_private from public, anon, authenticated, service_role;
grant select, insert on ielts_p064_private.grants, ielts_p064_private.consent to ielts_p064_authority;
grant update (revoked_at) on ielts_p064_private.grants to ielts_p064_authority;

do $$
declare rel text;
begin
  foreach rel in array array['learner_profiles','study_sessions','learning_events','submission_batches','vocabulary_state']
  loop
    execute format('grant select on learner_private.%I to ielts_p064_authority', rel);
    execute format('create policy p064_owner_read on learner_private.%I for select to ielts_p064_authority
      using (ielts_p064_private.scoped_owner(learner_id))', rel);
  end loop;
end
$$;
-- PostgreSQL requires an UPDATE privilege and policy to lock a row FOR UPDATE.
grant update (revision) on learner_private.learner_profiles to ielts_p064_authority;
create policy p064_owner_lock on learner_private.learner_profiles for update to ielts_p064_authority
  using (ielts_p064_private.scoped_owner(learner_id)) with check (false);

grant select on ielts_p063_private.attestations to ielts_p064_authority;
create policy p064_owned_evidence on ielts_p063_private.attestations for select to ielts_p064_authority
  using (ielts_p064_private.scoped_owner(owner_id));

create function ielts_p064_private.historical_fixture_write(owner uuid)
returns boolean language sql volatile security definer set search_path = pg_catalog, pg_temp as $$
  select current_setting('transaction_isolation') = 'read committed'
    and not exists (select from ielts_p064_private.enrollments e where e.learner_id = owner)
$$;
-- Historical exact retries skip insertion and still use the legacy receipt permission.
create policy p064_no_synthetic_bypass on learner_private.submission_batches as restrictive
  for insert to ielts_p03_writer with check (ielts_p064_private.historical_fixture_write(learner_id));

create function ielts_p064_private.compact_v1(document jsonb)
returns text language sql immutable strict set search_path = pg_catalog, pg_temp as $$
  select case jsonb_typeof(document)
    when 'object' then (select '{' || coalesce(string_agg(to_json(key)::text || ':' ||
      ielts_p064_private.compact_v1(value), ',' order by key collate "C"), '') || '}' from jsonb_each(document))
    when 'array' then (select '[' || coalesce(string_agg(ielts_p064_private.compact_v1(value), ',' order by i), '')
      || ']' from jsonb_array_elements(document) with ordinality a(value,i))
    else document::text end
$$;
create function ielts_p064_private.digest_v1(document jsonb)
returns text language sql immutable strict set search_path = pg_catalog, pg_temp as $$
  select encode(sha256(convert_to(ielts_p064_private.compact_v1(document), 'UTF8')), 'hex')
$$;

create function ielts_p064_private.request_v1(scope jsonb, operation text, body jsonb)
returns jsonb language plpgsql volatile security definer
set search_path = pg_catalog, pg_temp
set lock_timeout = '750ms'
as $$
<<request_scope>>
declare
  owner uuid := (scope->>'owner_id')::uuid;
  installation uuid := (scope->>'installation_id')::uuid;
  auth_id uuid := (scope->>'auth_session_id')::uuid;
  session_id uuid := (body->>'session_id')::uuid;
  action_id uuid := (body #>> '{action,id}')::uuid;
  grant_id uuid := (body->>'grant_id')::uuid;
  is_settings boolean := operation in ('enable','disable','state');
  enrollment ielts_p064_private.enrollments;
  profile learner_private.learner_profiles;
  checkpoint jsonb;
  last_observed timestamptz;
  setting ielts_p064_private.consent;
  grant_record ielts_p064_private.grants;
  observations jsonb;
  chunks jsonb;
  chunk jsonb;
  event jsonb;
  evidence_ref jsonb;
  proof ielts_p063_private.attestations;
  manifest jsonb := body->'manifest';
  native_action jsonb := body->'action';
  confirmation jsonb := body->'confirmation';
  expected_type text;
  mode text;
  version bigint;
  ordinal integer := 0;
  accepted uuid[] := '{}';
  batch_ids uuid[] := '{}';
  start_time timestamptz;
  action_time timestamptz;
  instant timestamptz;
begin
  if current_setting('transaction_isolation') <> 'read committed'
     or scope is null or body is null or octet_length(body::text) > 2097152 then
    return '{"status":"REJECTED","code":"INVALID_REQUEST"}';
  end if;
  select * into enrollment from ielts_p064_private.enrollments e
    where e.learner_id = owner and e.installation_id = installation
      and e.resource = scope->>'resource' and e.client = scope->>'client'
      and session_user = case when is_settings then e.settings_login else e.save_login end;
  if not found then raise insufficient_privilege; end if;
  select * into profile from learner_private.learner_profiles p where p.learner_id = owner for update;
  instant := clock_timestamp();
  if not found or not coalesce((scope->>'jwt_expiry')::bigint > extract(epoch from instant), false)
     or not exists (select from auth.sessions s where s.id = auth_id and s.user_id = owner
        and s.oauth_client_id is null and (s.not_after is null or s.not_after > instant)) then
    raise insufficient_privilege;
  end if;

  select * into setting from ielts_p064_private.consent c where c.learner_id = owner order by c.version desc limit 1;
  version := coalesce(setting.version, 0);

  if is_settings then
    if operation <> 'state' then
      if action_id is null or native_action->>'kind' is distinct from operation then raise insufficient_privilege; end if;
      if exists (select from ielts_p064_private.consent c where c.learner_id = owner and c.action_id = request_scope.action_id) then
        if not exists (select from ielts_p064_private.consent c where c.learner_id = owner
            and c.action_id = request_scope.action_id and c.enabled = (operation = 'enable') and c.auth_session_id = auth_id) then
          raise insufficient_privilege;
        end if;
      else
        insert into ielts_p064_private.consent (learner_id,version,action_id,auth_session_id,enabled)
          values (owner, version + 1, action_id, auth_id, operation = 'enable') returning * into setting;
      end if;
    end if;
    return jsonb_build_object('status','OK','manual',true,'session_end',true,
      'auto_save',coalesce(setting.enabled,false),'consent_version',coalesce(setting.version,0));
  end if;

  if operation = 'candidates' then
    select coalesce(jsonb_agg(to_jsonb(s) - 'learner_id' order by s.session_id), '[]') into observations
    from (select * from learner_private.study_sessions s where s.learner_id = owner
      and s.status in ('active','paused') and (body->>'skill' is null or s.skill::text = body->>'skill')
      order by s.session_id limit 11) s;
    return jsonb_build_object('status','OK','choices',observations,'incomplete',jsonb_array_length(observations) = 11);
  end if;
  if session_id is null then raise insufficient_privilege; end if;
  select to_jsonb(s) - 'learner_id' into checkpoint from learner_private.study_sessions s
    where s.learner_id = owner and s.session_id = request_scope.session_id;
  select l.observed_at into last_observed from learner_private.learning_events l
    where l.learner_id = owner and l.session_id = request_scope.session_id order by l.commit_sequence desc limit 1;
  last_observed := coalesce(last_observed, (checkpoint->>'opened_at')::timestamptz);
  if operation = 'stop' or operation = 'revoke' then
    if action_id is null or native_action->>'kind' is distinct from operation then raise insufficient_privilege; end if;
    if operation = 'revoke' and grant_id is null then raise insufficient_privilege; end if;
    update ielts_p064_private.grants g set revoked_at = clock_timestamp()
      where g.learner_id = owner and g.scope - 'jwt_expiry' = request_v1.scope - 'jwt_expiry'
        and g.manifest->>'session_id' = request_scope.session_id::text and g.revoked_at is null
        and (operation = 'stop' or g.grant_id = request_scope.grant_id);
    return jsonb_build_object('status','OK','checkpoint',checkpoint,'owner_revision',profile.revision);
  end if;
  if operation = 'snapshot' then
    select coalesce(jsonb_agg(jsonb_build_object(
      'event', a.record->'event',
      'capture_order', a.issued_at,
      'reference', jsonb_build_object('id',a.observation_id,'event_digest',a.event_digest,'evidence_digest',a.evidence_digest),
      'committed', b.p03_request_events->(l.batch_position - 1) = a.record->'event' and
        encode(sha256(convert_to((b.p03_request_events->(l.batch_position - 1))::text,'UTF8')),'hex') = a.event_digest,
      'introduction', case when a.event_id::text <> a.record->>'introduction_event_id'
        then a.record->>'introduction_event_id' end,
      'introduction_committed', exists (
        select from learner_private.learning_events i join learner_private.vocabulary_state v
          on (v.learner_id,v.entry_key) = (i.learner_id,i.entry_key)
        where i.learner_id = owner and i.event_id::text = a.record->>'introduction_event_id'
          and i.policy_version = 'learning-policy-v1' and i.event_type = 'ITEM_INTRODUCED'
          and v.policy_version = i.policy_version and i.entry_key = a.record #>> '{event,payload,entry_key}'
          and i.observed_at <= (a.record #>> '{event,observed_at}')::timestamptz),
      'last_item_observed_at', (select p.observed_at from learner_private.learning_events p
        where p.learner_id = owner and p.entry_key = a.record #>> '{event,payload,entry_key}'
        order by p.commit_sequence desc limit 1)
    ) order by a.issued_at,a.observation_id), '[]') into observations
    from (select * from ielts_p063_private.attestations p where p.owner_id = owner and p.installation_id = installation
          and p.session_id = request_scope.session_id order by p.issued_at,p.observation_id limit 129) a
    left join learner_private.learning_events l on (l.learner_id,l.event_id) = (a.owner_id,a.event_id)
    left join learner_private.submission_batches b on (b.learner_id,b.batch_id) = (l.learner_id,l.batch_id);
    return jsonb_build_object('status','OK','checkpoint',checkpoint,'owner_revision',profile.revision,
      'consent_version',version,'auto_save',coalesce(setting.enabled,false),'last_observed_at',last_observed,
      'observations',observations,'incomplete',jsonb_array_length(observations) = 129);
  end if;

  if operation = 'check_submission' then
    select * into grant_record from ielts_p064_private.grants g
      where (g.learner_id,g.grant_id) = (owner,request_scope.grant_id);
    if not found or grant_record.scope - 'jwt_expiry' <> scope - 'jwt_expiry'
       or grant_record.manifest->>'session_id' <> session_id::text then
      return '{"status":"REJECTED","code":"GRANT_SCOPE_MISMATCH"}';
    end if;
    if grant_record.revoked_at is not null or grant_record.expires_at <= clock_timestamp()
       or (grant_record.manifest->>'consent_version')::bigint <> version then
      return '{"status":"REJECTED","code":"GRANT_INACTIVE"}';
    end if;
    if body->>'manifest_digest' is distinct from grant_record.manifest_digest then
      return '{"status":"REJECTED","code":"EXACT_DOCUMENT_REQUIRED"}';
    end if;
    manifest := grant_record.manifest;
    if not exists (select from jsonb_array_elements(manifest->'batches') c
       where (c->'document')::text = (body->'document')::text) then
      return '{"status":"REJECTED","code":"EXACT_DOCUMENT_REQUIRED"}';
    end if;
    native_action := grant_record.action;
  elsif operation <> 'issue' or grant_id is null then
    raise insufficient_privilege;
  end if;

  mode := manifest->>'mode';
  action_time := (native_action->>'observed_at')::timestamptz;
  if (manifest->>'version', manifest->>'policy', manifest->>'resource', manifest->>'owner_id',
        manifest->>'installation_id', manifest->>'session_id')
      is distinct from ('p06-4-manifest-v1', 'learning-policy-v1', enrollment.resource, owner::text,
        installation::text, session_id::text)
     or (manifest->>'initial_owner_revision')::bigint is distinct from profile.revision
     or (manifest->>'initial_session_revision')::bigint is distinct from (checkpoint->>'revision')::bigint
     or manifest->>'session_status' is distinct from checkpoint->>'status'
     or (manifest->>'consent_version')::bigint is distinct from version then
    return '{"status":"REJECTED","code":"SNAPSHOT_CHANGED"}';
  end if;
  if coalesce(mode,'') not in ('manual','session_end','pause_save','auto')
     or manifest->>'operation' is distinct from (case mode when 'session_end' then 'append_and_close'
       when 'pause_save' then 'append_and_pause' else 'append_observations' end)
     or manifest->>'consent_basis' is distinct from (case mode when 'auto' then 'standing' else 'explicit' end)
     or mode is distinct from native_action->>'kind'
     or manifest->>'action_id' is distinct from native_action->>'id'
     or checkpoint->>'status' in ('closed','unknown')
     or (mode = 'pause_save' and checkpoint->>'status' = 'paused')
     or (mode = 'auto' and not coalesce(setting.enabled,false))
     or action_time is null or action_time > instant then
    return '{"status":"REJECTED","code":"ACTION_NOT_AUTHORIZED"}';
  end if;

  chunks := manifest->'batches';
  if jsonb_typeof(chunks) is distinct from 'array' or jsonb_array_length(chunks) not between 1 and 130
     or jsonb_typeof(manifest->'evidence') is distinct from 'array'
     or jsonb_typeof(manifest->'required_event_ids') is distinct from 'array'
     or jsonb_array_length(manifest->'required_event_ids') not between 1 and 130
     or jsonb_typeof(manifest->'pending') is distinct from 'array'
     or exists (select from jsonb_array_elements(manifest->'pending') p
       where p->'required' is distinct from 'false'::jsonb) then
    return '{"status":"REJECTED","code":"MANIFEST_INVALID"}';
  end if;
  expected_type := case mode when 'session_end' then 'SESSION_CLOSED' when 'pause_save' then 'SESSION_PAUSED' end;
  start_time := last_observed;
  for chunk in select value from jsonb_array_elements(chunks) loop
    if jsonb_typeof(chunk #> '{document,events}') is distinct from 'array'
       or jsonb_array_length(chunk #> '{document,events}') not between 1 and 100
       or (chunk #>> '{document,batch_id}')::uuid is null
       or (chunk #>> '{document,batch_id}')::uuid = any(batch_ids)
       or (chunk->'document') - array['events','batch_id'] <> '{}'::jsonb
       or octet_length(ielts_p064_private.compact_v1(chunk->'document')) > 262144
       or chunk->>'digest' is distinct from ielts_p064_private.digest_v1(chunk->'document')
       or exists (
         with recursive children(value, level) as (
           select chunk->'document', 1
           union all
           select c.value, p.level + 1 from children p
           cross join lateral (
             select value from jsonb_each(case when jsonb_typeof(p.value) = 'object' then p.value else '{}' end)
             union all
             select value from jsonb_array_elements(case when jsonb_typeof(p.value) = 'array' then p.value else '[]' end)
           ) c where p.level <= 16
         )
         select from children where level > 16
       ) then
      return '{"status":"REJECTED","code":"CHUNK_INVALID"}';
    end if;
    batch_ids := array_append(batch_ids, (chunk #>> '{document,batch_id}')::uuid);
    for event in select value from jsonb_array_elements(chunk #> '{document,events}') loop
      evidence_ref := manifest->'evidence'->ordinal;
      ordinal := ordinal + 1;
      if event->>'session_id' is distinct from session_id::text
         or chunk->>'policy' is distinct from event->>'policy_version'
         or event->>'event_id' is distinct from evidence_ref->>'event_id'
         or event->>'event_id' is distinct from manifest->'required_event_ids'->>(ordinal - 1)
         or (event->>'event_id')::uuid is null or (event->>'event_id')::uuid = any(accepted)
         or (event->>'expected_revision')::bigint is distinct from profile.revision + ordinal - 1
         or event->>'contract_version' is distinct from '1'
         or event ?| array['import_id','correction_of_event_id']
         or exists (select from learner_private.learning_events l where l.learner_id = owner
                    and l.event_id = (event->>'event_id')::uuid)
         or not coalesce(learner_private.valid_payload_v1(
           (event->>'event_type')::learner_private.event_kind, event->'payload'),false)
         or octet_length((event->'payload')::text) > 32768
         or coalesce(event->>'observed_at','') !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,6})?Z$'
         or (event->>'observed_at')::timestamptz < start_time
         or (event->>'observed_at')::timestamptz > action_time
         or event->>'timezone' is distinct from profile.timezone
         or (event->>'local_date')::date is distinct from
           ((event->>'observed_at')::timestamptz at time zone profile.timezone)::date
         or (event->>'utc_offset_seconds')::integer is distinct from extract(epoch from
           ((event->>'observed_at')::timestamptz at time zone profile.timezone) -
           ((event->>'observed_at')::timestamptz at time zone 'UTC')) then
        return '{"status":"REJECTED","code":"EVENT_SCOPE_MISMATCH"}';
      end if;
      if event->>'event_type' = 'SESSION_OPENED' and event->>'policy_version' = 'p03-synthetic-v1'
         and checkpoint is null and ordinal = 1 and evidence_ref->>'kind' = 'opening'
         and evidence_ref->>'id' = body #>> '{opening,id}' and operation = 'issue' then
        if (body #> '{opening,checkpoint}')::text is distinct from (event->'payload')::text
           or body #>> '{opening,observed_at}' is distinct from event->>'observed_at' then
          return '{"status":"REJECTED","code":"OPENING_EVIDENCE_MISMATCH"}';
        end if;
      elsif event->>'event_type' = 'SESSION_OPENED' and event->>'policy_version' = 'p03-synthetic-v1'
         and checkpoint is null and ordinal = 1 and operation = 'check_submission' then
        null; -- The immutable stored document was checked against the original native opening.
      elsif event->>'event_type' = expected_type and event->>'policy_version' = 'p03-synthetic-v1'
         and ordinal = jsonb_array_length(manifest->'required_event_ids')
         and evidence_ref->>'kind' = 'action' and evidence_ref->>'id' = native_action->>'id'
         and event->>'observed_at' = native_action->>'observed_at'
         and (event->'payload')::text = (manifest->'unfinished')::text
         and (checkpoint is null or event->'payload' = jsonb_build_object(
           'current_item', checkpoint->'current_item', 'next_action', checkpoint->'next_action',
           'attempted_scope', checkpoint->'attempted_scope', 'observed_outcomes', checkpoint->'observed_outcomes')) then
        if mode = 'session_end' and manifest->>'close_event_id' is distinct from event->>'event_id' then
          return '{"status":"REJECTED","code":"CLOSURE_SCOPE_MISMATCH"}';
        end if;
      elsif event->>'event_type' in ('ITEM_INTRODUCED','ITEM_REENCOUNTERED','ITEM_ASSESSED')
         and event->>'policy_version' = 'learning-policy-v1' and evidence_ref->>'kind' = 'attestation'
         and (checkpoint->>'status' = 'active' or (checkpoint is null and ordinal > 1)) then
        select * into proof from ielts_p063_private.attestations a
          where (a.owner_id,a.installation_id,a.session_id,a.event_id) =
            (owner,installation,request_scope.session_id,(event->>'event_id')::uuid);
        if not found or proof.observation_id::text is distinct from evidence_ref->>'id'
           or proof.record #>> '{observation,auth_session_id}' is distinct from auth_id::text
           or proof.event_digest is distinct from evidence_ref->>'event_digest'
           or proof.evidence_digest is distinct from evidence_ref->>'evidence_digest'
           or proof.event_digest <> encode(sha256(convert_to(event::text,'UTF8')),'hex')
           or proof.evidence_digest <> encode(sha256(convert_to(proof.record::text,'UTF8')),'hex')
           or (proof.record->'event')::text is distinct from event::text
           or (event->>'event_type' <> 'ITEM_INTRODUCED' and (
             proof.record->>'introduction_event_id' is distinct from evidence_ref->>'depends_on'
             or (not coalesce((evidence_ref->>'depends_on')::uuid = any(accepted),false) and not exists (
               select from learner_private.learning_events i join learner_private.vocabulary_state v
                 on (v.learner_id,v.entry_key) = (i.learner_id,i.entry_key)
               where i.learner_id = owner and i.event_id::text = evidence_ref->>'depends_on'
                 and i.event_type = 'ITEM_INTRODUCED' and i.policy_version = v.policy_version
                 and v.policy_version = 'learning-policy-v1' and i.entry_key = event #>> '{payload,entry_key}')))
           ) then
          return '{"status":"REJECTED","code":"EVIDENCE_MISMATCH"}';
        end if;
      else
        return '{"status":"REJECTED","code":"OPERATION_NOT_PERMITTED"}';
      end if;
      start_time := (event->>'observed_at')::timestamptz;
      accepted := array_append(accepted,(event->>'event_id')::uuid);
    end loop;
  end loop;
  if ordinal <> jsonb_array_length(manifest->'evidence') or ordinal <> jsonb_array_length(manifest->'required_event_ids')
     or (expected_type is not null and event->>'event_type' is distinct from expected_type)
     or (mode <> 'session_end' and manifest->>'close_event_id' is not null)
     or (checkpoint is null and ordinal <= (case when expected_type is null then 1 else 2 end))
     or profile.revision + ordinal > 9007199254740991 then
    return '{"status":"REJECTED","code":"MANIFEST_INVALID"}';
  end if;

  if operation = 'check_submission' then
    return jsonb_build_object('status','PENDING','code',case when jsonb_array_length(chunks) > 1
      then 'DURABLE_MANIFEST_REQUIRED' else 'PERSISTENCE_UNAVAILABLE' end);
  end if;
  if (confirmation->>'id')::uuid is null or confirmation->>'decision' is distinct from 'approved'
     or confirmation->>'proposal_digest' is distinct from ielts_p064_private.digest_v1(manifest)
     or action_time <= instant - interval '5 minutes' then
    return '{"status":"REJECTED","code":"CONFIRMATION_REQUIRED"}';
  end if;
  insert into ielts_p064_private.grants (learner_id,grant_id,scope,action,confirmation,manifest,manifest_digest,issued_at,expires_at)
    values (owner,request_scope.grant_id,scope,native_action,confirmation,manifest,confirmation->>'proposal_digest',
      instant,least(instant + interval '5 minutes', to_timestamp((scope->>'jwt_expiry')::bigint)))
    returning * into grant_record;
  return jsonb_build_object('status','AUTHORIZED_PENDING','version','p06-4-grant-v1','grant_id',grant_record.grant_id,
    'manifest_digest',grant_record.manifest_digest,'issued_at',grant_record.issued_at,'expires_at',grant_record.expires_at,
    'revoked_at',grant_record.revoked_at,'write_authorized',false);
exception
  when insufficient_privilege then return '{"status":"DENIED"}';
  when lock_not_available or serialization_failure or deadlock_detected then
    return '{"status":"CONFLICT","code":"RETRY_TRANSACTION"}';
  when unique_violation then return '{"status":"REJECTED","code":"ACTION_ALREADY_USED"}';
  when data_exception then return '{"status":"REJECTED","code":"INVALID_REQUEST"}';
end
$$;

revoke all on all functions in schema ielts_p064_private from public, anon, authenticated, service_role;
grant execute on function ielts_p064_private.scoped_owner(uuid), ielts_p064_private.compact_v1(jsonb),
  ielts_p064_private.digest_v1(jsonb) to ielts_p064_authority;
grant ielts_p064_authority to postgres with inherit false, set true;
grant create on schema ielts_p064_private to ielts_p064_authority;
alter function ielts_p064_private.historical_fixture_write(uuid) owner to ielts_p064_authority;
alter function ielts_p064_private.request_v1(jsonb,text,jsonb) owner to ielts_p064_authority;
set local role ielts_p064_authority;
grant execute on function ielts_p064_private.historical_fixture_write(uuid) to ielts_p03_writer;
grant execute on function ielts_p064_private.request_v1(jsonb,text,jsonb) to ielts_p064_save, ielts_p064_settings;
reset role;
revoke create on schema ielts_p064_private from ielts_p064_authority;
revoke ielts_p064_authority from postgres;
