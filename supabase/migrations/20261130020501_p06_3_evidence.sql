-- P06.3 is inert until a disposable lab provisions private ingress and Auth grants.
create role ielts_p063_authority nologin noinherit nobypassrls;
create role ielts_p063_ingress nologin noinherit nobypassrls;
create schema ielts_p063_private;
revoke all on schema ielts_p063_private from public, anon, authenticated, service_role;
grant usage on schema ielts_p063_private to ielts_p063_authority, ielts_p063_ingress;

create table ielts_p063_private.contexts (
  ingress name not null,
  installation_id uuid not null,
  owner_id uuid not null references learner_private.learner_profiles(learner_id),
  session_id uuid not null,
  timezone text not null,
  primary key (ingress, session_id),
  unique (installation_id, owner_id, session_id)
);
create table ielts_p063_private.attestations (
  installation_id uuid not null,
  owner_id uuid not null,
  session_id uuid not null,
  observation_id uuid not null,
  exercise_id uuid not null,
  event_id uuid not null,
  record jsonb not null check (jsonb_typeof(record) = 'object' and octet_length(record::text) <= 12288),
  event_digest text not null check (event_digest ~ '^[0-9a-f]{64}$'),
  evidence_digest text not null check (evidence_digest ~ '^[0-9a-f]{64}$'),
  issued_at timestamptz not null default clock_timestamp(),
  primary key (installation_id, owner_id, observation_id),
  unique (installation_id, owner_id, event_id),
  unique (installation_id, owner_id, exercise_id),
  foreign key (installation_id, owner_id, session_id)
    references ielts_p063_private.contexts(installation_id, owner_id, session_id)
);
create unique index p063_first_introduction on ielts_p063_private.attestations
  (installation_id, owner_id, (record #>> '{event,payload,entry_key}'))
  where record->>'scope' = 'LEXICAL_INTRODUCTION';

alter table ielts_p063_private.contexts enable row level security;
alter table ielts_p063_private.contexts force row level security;
alter table ielts_p063_private.attestations enable row level security;
alter table ielts_p063_private.attestations force row level security;
revoke all on all tables in schema ielts_p063_private from public, anon, authenticated, service_role;
grant select on ielts_p063_private.contexts to ielts_p063_authority;
grant select, insert on ielts_p063_private.attestations to ielts_p063_authority;
create policy ingress_context on ielts_p063_private.contexts for select to ielts_p063_authority
  using (ingress = session_user);
create policy owner_evidence_read on ielts_p063_private.attestations for select to ielts_p063_authority
  using (exists (select from ielts_p063_private.contexts b
    where (b.installation_id, b.owner_id, b.session_id) =
      (attestations.installation_id, attestations.owner_id, attestations.session_id)
      and b.ingress = session_user));
create policy owner_evidence_insert on ielts_p063_private.attestations for insert to ielts_p063_authority
  with check (exists (select from ielts_p063_private.contexts b
    where (b.installation_id, b.owner_id, b.session_id) =
      (attestations.installation_id, attestations.owner_id, attestations.session_id)
      and b.ingress = session_user));

create function ielts_p063_private.context_v1(installation uuid, owner_id uuid, learning_session uuid,
    auth_session uuid, jwt_expiry bigint)
returns text language plpgsql stable security definer
set search_path = pg_catalog, pg_temp as $$
declare zone text;
begin
  select b.timezone into zone from ielts_p063_private.contexts b
  where (b.installation_id, b.owner_id, b.session_id, b.ingress) =
    (installation, context_v1.owner_id, learning_session, session_user);
  if zone is null or jwt_expiry is null or jwt_expiry <= extract(epoch from statement_timestamp()) then
    return null;
  end if;
  if exists (select from auth.sessions s
    where (s.id, s.user_id) = (auth_session, context_v1.owner_id)
      and s.oauth_client_id is null and (s.not_after is null or s.not_after > statement_timestamp())) then
    return zone;
  end if;
  return null;
end
$$;

create function ielts_p063_private.evidence_v1(installation uuid, owner_id uuid, learning_session uuid,
    auth_session uuid, jwt_expiry bigint, requested_event uuid)
returns jsonb language sql stable security definer set search_path = pg_catalog, pg_temp as $$
  select a.record || jsonb_build_object('event_digest', a.event_digest,
    'evidence_digest', a.evidence_digest, 'issued_at', a.issued_at)
  from ielts_p063_private.attestations a
  where ielts_p063_private.context_v1(installation, owner_id, learning_session, auth_session, jwt_expiry) is not null
    and (a.installation_id, a.owner_id, a.event_id) = (installation, evidence_v1.owner_id, requested_event)
$$;

create function ielts_p063_private.attest_v1(installation uuid, owner_id uuid, learning_session uuid,
    auth_session uuid, jwt_expiry bigint, evidence jsonb)
returns jsonb language plpgsql security definer set search_path = pg_catalog, pg_temp as $$
declare
  zone text := ielts_p063_private.context_v1(installation, owner_id, learning_session, auth_session, jwt_expiry);
  event_doc jsonb := evidence->'event';
  captured jsonb := evidence->'observation';
  bound ielts_p063_private.attestations;
  intro jsonb;
  observed timestamptz;
  observation uuid;
  exercise uuid;
  event uuid;
  kind text := event_doc->>'event_type';
  scope text := evidence->>'scope';
  inserted boolean;
begin
  if zone is null then
    return jsonb_build_object('status','REJECTED','code','AUTH_CONTEXT_REQUIRED');
  end if;
  if jsonb_typeof(evidence) is distinct from 'object' or octet_length(evidence::text) > 12288
    or not (evidence ?& array['version','scope','observation','event','introduction_event_id','eligible'])
    or evidence - array['version','scope','observation','event','introduction_event_id','eligible'] <> '{}'::jsonb
    or evidence->>'version' is distinct from 'p06-3-evidence-v1'
    or event_doc->>'policy_version' is distinct from 'learning-policy-v1'
    or event_doc->'contract_version' is distinct from '1'::jsonb
    or jsonb_typeof(evidence->'eligible') is distinct from 'boolean'
    or jsonb_typeof(captured) is distinct from 'object'
    or captured - array['version','installation_id','owner_id','auth_session_id','session_id','client',
      'observation_id','exercise_id','activity_ref','source','action','mode','medium','observed_at','local_date','timezone',
      'utc_offset_seconds'] <> '{}'::jsonb
    or captured->>'version' is distinct from 'p06-3-observation-v1'
    or captured->>'client' is distinct from 'p06-3-local-fixture'
    or captured->>'installation_id' is distinct from installation::text
    or captured->>'owner_id' is distinct from owner_id::text
    or captured->>'session_id' is distinct from learning_session::text
    or captured->>'auth_session_id' is distinct from auth_session::text
    or event_doc->>'session_id' is distinct from learning_session::text
    or jsonb_typeof(captured->'source') is distinct from 'object'
    or event_doc->'source' is distinct from captured->'source'
    or not coalesce((kind, scope) in (
      ('ITEM_INTRODUCED','LEXICAL_INTRODUCTION'), ('ITEM_REENCOUNTERED','LEXICAL_ENCOUNTER'),
      ('ITEM_ASSESSED','OBJECTIVE_EXACT_FORM')), false)
    or not coalesce((kind, captured->>'action') in (
      ('ITEM_INTRODUCED','introduce'), ('ITEM_REENCOUNTERED','encounter'), ('ITEM_ASSESSED','submit')), false)
    or captured->>'medium' is distinct from 'text'
    or captured->>'activity_ref' is distinct from
      (case when kind = 'ITEM_ASSESSED' then 'EX-AUTH-VOC-EDU-01:3' else 'VOC-AUTH-EDU-001' end)
    or event_doc #>> '{payload,entry_key}' is null
    or (kind = 'ITEM_ASSESSED' and (not coalesce(captured->>'mode' in ('independent','assisted'), false)
      or event_doc #> '{payload,new_context}' is distinct from 'false'::jsonb
      or event_doc #>> '{payload,evidence}' is distinct from 'p06-3-authored-exact-form-v1'
      or event_doc #>> '{payload,assessment_kind}' is distinct from 'review'
      or not coalesce((captured->>'mode', event_doc #>> '{payload,outcome}', event_doc #>> '{payload,assistance}')
        in (('independent','recalled','none'), ('independent','failed','none'),
            ('assisted','assisted','hint'), ('assisted','failed','hint')), false)))
  then
    return jsonb_build_object('status','REJECTED','code','EVIDENCE_BINDING_MISMATCH');
  end if;

  event := (event_doc->>'event_id')::uuid;
  observation := (captured->>'observation_id')::uuid;
  exercise := (captured->>'exercise_id')::uuid;
  observed := (captured->>'observed_at')::timestamptz;
  if event is null or exercise is null or observation is null or observed is null
    or not isfinite(observed) or observed > clock_timestamp()
    or captured->>'timezone' is distinct from zone
    or captured->>'local_date' is distinct from (observed at time zone zone)::date::text
    or captured->'utc_offset_seconds' is distinct from to_jsonb(extract(epoch from
        (observed at time zone zone) - (observed at time zone 'UTC'))::integer)
    or event_doc->'observed_at' is distinct from captured->'observed_at'
    or event_doc->'timezone' is distinct from captured->'timezone'
    or event_doc->'utc_offset_seconds' is distinct from captured->'utc_offset_seconds'
    or event_doc->'local_date' is distinct from captured->'local_date'
  then
    return jsonb_build_object('status','REJECTED','code','EVIDENCE_BINDING_MISMATCH');
  end if;

  if kind = 'ITEM_INTRODUCED' then
    if evidence->>'introduction_event_id' is distinct from event::text then
      return jsonb_build_object('status','REJECTED','code','INTRODUCTION_REQUIRED');
    end if;
  else
    select a.record into intro from ielts_p063_private.attestations a
    where (a.installation_id, a.owner_id, a.event_id) =
      (installation, attest_v1.owner_id, (evidence->>'introduction_event_id')::uuid)
      and a.record->>'scope' = 'LEXICAL_INTRODUCTION'
      and a.record #> '{event,source}' = event_doc->'source'
      and a.record #>> '{event,payload,entry_key}' = event_doc #>> '{payload,entry_key}'
      and (a.record #>> '{observation,observed_at}')::timestamptz < observed;
    if intro is null or (kind = 'ITEM_ASSESSED' and (
      intro->'eligible' is distinct from 'true'::jsonb
      or intro #>> '{observation,session_id}' = learning_session::text)) then
      return jsonb_build_object('status','REJECTED','code','INTRODUCTION_REQUIRED');
    end if;
  end if;

  insert into ielts_p063_private.attestations
    (installation_id, owner_id, session_id, observation_id, exercise_id, event_id, record, event_digest, evidence_digest)
    values (installation, owner_id, learning_session, observation, exercise, event, evidence,
      encode(sha256(convert_to(event_doc::text, 'UTF8')), 'hex'),
      encode(sha256(convert_to(evidence::text, 'UTF8')), 'hex'))
    on conflict do nothing returning * into bound;
  inserted := found;
  if not inserted then
    select a.* into bound from ielts_p063_private.attestations a where
      (a.installation_id, a.owner_id, a.observation_id) = (installation, attest_v1.owner_id, observation);
    if not found or bound.record::text is distinct from evidence::text then
      return jsonb_build_object('status','RECONCILE','code','OBSERVATION_ALREADY_BOUND');
    end if;
  end if;
  return jsonb_build_object('status',case when inserted then 'VALIDATED' else 'ALREADY_VALIDATED' end,
    'attestation',jsonb_build_object('version','p06-3-attestation-v1','observation_id',observation,
      'event_id',event,'event_digest',bound.event_digest,'evidence_digest',bound.evidence_digest,'scope',scope,
      'policy_version','learning-policy-v1'),'write_authorized',false);
exception when data_exception then
  return jsonb_build_object('status','REJECTED','code','EVIDENCE_BINDING_MISMATCH');
end
$$;

revoke all on all functions in schema ielts_p063_private from public, anon, authenticated, service_role;
grant ielts_p063_authority to postgres with inherit false, set true;
grant create on schema ielts_p063_private to ielts_p063_authority;
alter function ielts_p063_private.context_v1(uuid,uuid,uuid,uuid,bigint) owner to ielts_p063_authority;
alter function ielts_p063_private.evidence_v1(uuid,uuid,uuid,uuid,bigint,uuid) owner to ielts_p063_authority;
alter function ielts_p063_private.attest_v1(uuid,uuid,uuid,uuid,bigint,jsonb) owner to ielts_p063_authority;
set local role ielts_p063_authority;
grant execute on function ielts_p063_private.context_v1(uuid,uuid,uuid,uuid,bigint),
  ielts_p063_private.evidence_v1(uuid,uuid,uuid,uuid,bigint,uuid),
  ielts_p063_private.attest_v1(uuid,uuid,uuid,uuid,bigint,jsonb) to ielts_p063_ingress;
reset role;
revoke create on schema ielts_p063_private from ielts_p063_authority;
revoke ielts_p063_authority from postgres;
