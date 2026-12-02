-- Phase C1 hosted candidate only. No event or grant insertion.
-- Apply transactionally; source hashes enforce exact approved baseline.
DO $gate$
BEGIN
 IF current_user<>'postgres' OR session_user<>'postgres'
 OR NOT EXISTS (SELECT FROM pg_proc WHERE oid='ielts_p063_private.attest_v1(uuid,uuid,uuid,uuid,bigint,jsonb)'::regprocedure AND md5(prosrc)='21c90e4b4d6d8a3852f692b2b4f9642f')
 OR NOT EXISTS (SELECT FROM pg_proc WHERE oid='ielts_r04_study.valid_event(jsonb)'::regprocedure AND md5(prosrc)='fb6e4597a995ed0a7d669643489c7b02')
 OR NOT EXISTS (SELECT FROM pg_proc WHERE oid='ielts_r04_study.proofs(uuid,uuid,uuid,uuid,bigint,jsonb,boolean)'::regprocedure AND md5(prosrc)='914236a3e05c039a2f5c4e6456b4df37')
 OR NOT EXISTS (SELECT FROM pg_proc WHERE oid='ielts_r04_study.valid_approval(jsonb,jsonb,bigint)'::regprocedure AND md5(prosrc)='df825f4ba687d35616628196b503e80b')
 OR NOT EXISTS (SELECT FROM pg_proc WHERE oid='ielts_p065_private.serialize_capture()'::regprocedure AND md5(prosrc)='433462f7898c51583e7cce7903ba6902')
 OR NOT EXISTS (SELECT FROM learner_private.learner_profiles WHERE learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' AND revision=19)
 OR (SELECT count(*) FROM learner_private.learning_events WHERE learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d')<>19
 OR EXISTS (SELECT FROM learner_private.learning_events WHERE learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' AND event_type='ITEM_ASSESSED')
 OR EXISTS (SELECT FROM pg_roles WHERE rolname IN ('ielts_p063_authority','ielts_p065_executor') AND pg_has_role('postgres',oid,'SET'))
 OR has_schema_privilege('ielts_p063_authority','ielts_p063_private','CREATE')
 OR has_schema_privilege('ielts_p065_executor','ielts_p065_private','CREATE')
 OR has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
 THEN RAISE EXCEPTION 'PHASE_C1_BASELINE_MISMATCH'; END IF;
END $gate$;
CREATE OR REPLACE FUNCTION ielts_r04_study.valid_event(e jsonb)
 RETURNS boolean
 LANGUAGE sql
 STABLE
 SET search_path TO 'pg_catalog', 'pg_temp'
AS $function$
 SELECT EXISTS(SELECT FROM ielts_r04_study.catalog c WHERE c.source=e->'source'
 AND e->>'policy_version'='learning-policy-v1' AND e->>'contract_version'='1'
 AND ((e->>'event_type'='ITEM_INTRODUCED' AND e->'payload'=c.introduction)
 OR (e->>'event_type'='ITEM_REENCOUNTERED' AND e->'payload'=
   jsonb_build_object('entry_key',c.introduction->>'entry_key','evidence_type','authored-reencounter'))
 OR (e->>'event_type'='ITEM_ASSESSED'
   AND c.item_id='VOC-AUTH-EDU-001'
   AND c.source->>'commit_sha'='6d94fba4447b42eda8d2b9a782525a875258db16'
   AND c.introduction->>'kind'='vocabulary'
   AND (e #>> '{payload,outcome}',e #>> '{payload,assistance}') IN
       (('recalled','none'),('assisted','hint'),('failed','none'),('failed','hint'))
   AND e->'payload'=jsonb_build_object(
      'entry_key',c.introduction->>'entry_key','outcome',e #>> '{payload,outcome}',
      'new_context',false,'assessment_kind','review','assistance',e #>> '{payload,assistance}',
      'evidence','p06-3-authored-exact-form-v1'))))
$function$;
CREATE OR REPLACE FUNCTION ielts_r04_study.proofs(installation uuid, owner_id uuid, learning_session uuid, auth_session uuid, jwt_expiry bigint, records jsonb, capture boolean)
 RETURNS jsonb
 LANGUAGE plpgsql
 SET search_path TO 'pg_catalog', 'pg_temp'
AS $function$
DECLARE record_doc jsonb; obs jsonb; e jsonb; expected jsonb; result jsonb;
 refs jsonb:='[]'; ids text[]:='{}'; rev bigint; i integer:=0;
BEGIN
 IF session_user<>'ielts_r04_ingress'
 OR (owner_id,installation,learning_session) IS DISTINCT FROM
 ('6855d7d4-12b0-49db-a09c-f3f6b35a2d3d'::uuid,'35a55b55-ab3e-4e32-a375-843ea602bdae'::uuid,'c1ced769-165e-49c4-89fd-3390ef970153'::uuid)
 OR ielts_p063_private.context_v1(installation,owner_id,learning_session,auth_session,jwt_expiry) IS NULL
 OR jsonb_typeof(records) IS DISTINCT FROM 'array' OR jsonb_array_length(records) NOT BETWEEN 1 AND 30
 OR octet_length(records::text)>120000 OR capture IS NULL THEN RAISE insufficient_privilege; END IF;
 rev:=(records #>> '{0,event,expected_revision}')::bigint;
 FOR record_doc IN SELECT value FROM jsonb_array_elements(records) LOOP
   obs:=record_doc->'observation'; e:=record_doc->'event';
   IF NOT ielts_r04_study.valid_event(e)
   OR obs->>'client' IS DISTINCT FROM 'p06-7-chat-review-v1'
   OR NOT coalesce(
      (e->>'event_type' IN ('ITEM_INTRODUCED','ITEM_REENCOUNTERED')
        AND obs->>'mode'='teaching' AND obs->>'activity_ref'=e #>> '{source,item_id}')
      OR (e->>'event_type'='ITEM_ASSESSED' AND jsonb_array_length(records)=1
        AND record_doc->>'scope'='OBJECTIVE_EXACT_FORM' AND obs->>'action'='submit'
        AND obs->>'activity_ref'='EX-AUTH-VOC-EDU-01:3'
        AND (obs->>'mode',e #>> '{payload,outcome}',e #>> '{payload,assistance}') IN
         (('independent','recalled','none'),('independent','failed','none'),
          ('assisted','assisted','hint'),('assisted','failed','hint'))),false)
   OR obs->>'owner_id' IS DISTINCT FROM owner_id::text
   OR obs->>'installation_id' IS DISTINCT FROM installation::text
   OR obs->>'auth_session_id' IS DISTINCT FROM auth_session::text
   OR obs->>'session_id' IS DISTINCT FROM learning_session::text
   OR e->>'session_id' IS DISTINCT FROM learning_session::text
   OR obs->'source' IS DISTINCT FROM e->'source'
   OR record_doc->'eligible' IS DISTINCT FROM 'true'::jsonb
   OR (e->>'expected_revision')::bigint IS DISTINCT FROM rev+i
   OR e->>'event_id' IS NULL OR e->>'event_id'=ANY(ids)
   OR obs->>'observation_id' IS NULL
   THEN RAISE insufficient_privilege; END IF;
   ids:=array_append(ids,e->>'event_id'); i:=i+1;
   expected:=jsonb_build_object('id',obs->>'observation_id',
     'event_digest',encode(sha256(convert_to(e::text,'UTF8')),'hex'),
     'evidence_digest',encode(sha256(convert_to(record_doc::text,'UTF8')),'hex'));
   IF capture THEN
     result:=ielts_p063_private.attest_v1(installation,owner_id,learning_session,auth_session,jwt_expiry,record_doc);
     IF NOT coalesce(result->>'status' IN ('VALIDATED','ALREADY_VALIDATED'),false)
       OR result #>> '{attestation,observation_id}' IS DISTINCT FROM expected->>'id'
       OR result #>> '{attestation,event_id}' IS DISTINCT FROM e->>'event_id'
       OR result #>> '{attestation,event_digest}' IS DISTINCT FROM expected->>'event_digest'
       OR result #>> '{attestation,evidence_digest}' IS DISTINCT FROM expected->>'evidence_digest'
     THEN RAISE EXCEPTION 'STUDY_ATTEST_BATCH_REJECTED' USING ERRCODE='42501'; END IF;
   END IF;
   refs:=refs||jsonb_build_array(expected);
 END LOOP;
 RETURN refs;
END
$function$;
CREATE OR REPLACE FUNCTION ielts_r04_study.valid_approval(s jsonb, b jsonb, r bigint)
 RETURNS boolean
 LANGUAGE sql
 STABLE
 SET search_path TO 'pg_catalog', 'pg_temp'
AS $function$
 SELECT coalesce(
   session_user='ielts_r04_save' AND r>=3
   AND (s->>'owner_id',s->>'installation_id',s->>'resource',s->>'client',b->>'session_id')=
     ('6855d7d4-12b0-49db-a09c-f3f6b35a2d3d','35a55b55-ab3e-4e32-a375-843ea602bdae','urn:ielts:r04:hosted-pilot','r04-native-qualification-v1','c1ced769-165e-49c4-89fd-3390ef970153')
   AND (s->>'jwt_expiry')::bigint>extract(epoch FROM statement_timestamp())
   AND b #>> '{manifest,operation}'='append_observations'
   AND b #>> '{manifest,session_status}'='active'
   AND b #> '{manifest,pending}'='[]'
   AND b ?& ARRAY['expected_activity_revision','expected_activity_digest']
   AND jsonb_array_length(b #> '{manifest,batches}')=1
   AND jsonb_array_length(b #> '{manifest,batches,0,document,events}') BETWEEN 1 AND 30
   AND jsonb_array_length(b #> '{manifest,required_event_ids}')=jsonb_array_length(b #> '{manifest,batches,0,document,events}')
   AND jsonb_array_length(b #> '{manifest,evidence}')=jsonb_array_length(b #> '{manifest,required_event_ids}')
   AND NOT EXISTS(SELECT FROM jsonb_array_elements(b #> '{manifest,batches,0,document,events}') WITH ORDINALITY a(e,i)
     WHERE NOT ielts_r04_study.valid_event(e)
       OR (e->>'event_type'='ITEM_ASSESSED' AND jsonb_array_length(b #> '{manifest,batches,0,document,events}')<>1)
       OR e->>'event_id' IS DISTINCT FROM (b #> '{manifest,required_event_ids}')->>(i::integer-1)
       OR e->>'event_id' IS DISTINCT FROM (b #> '{manifest,evidence}')->(i::integer-1)->>'event_id'
       OR (b #> '{manifest,evidence}')->(i::integer-1)->>'kind' IS DISTINCT FROM 'attestation'
       OR e->>'session_id' IS DISTINCT FROM b->>'session_id'
       OR (e->>'expected_revision')::bigint IS DISTINCT FROM r+i-1),
   false)
$function$;
GRANT ielts_p063_authority TO postgres WITH INHERIT FALSE, SET TRUE;
GRANT CREATE ON SCHEMA ielts_p063_private TO ielts_p063_authority;
SET LOCAL ROLE ielts_p063_authority;
CREATE OR REPLACE FUNCTION ielts_p063_private.attest_v1(installation uuid, owner_id uuid, learning_session uuid, auth_session uuid, jwt_expiry bigint, evidence jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'pg_catalog', 'pg_temp'
AS $function$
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
    or (captured->>'client' is distinct from 'p06-3-local-fixture' and not coalesce(
      session_user='ielts_r04_ingress' AND captured->>'client'='p06-7-chat-review-v1'
      AND evidence->'eligible'='true'::jsonb
      AND ((kind IN ('ITEM_INTRODUCED','ITEM_REENCOUNTERED') AND captured->>'mode'='teaching')
       OR (kind='ITEM_ASSESSED' AND scope='OBJECTIVE_EXACT_FORM'
          AND captured->>'action'='submit' AND captured->>'activity_ref'='EX-AUTH-VOC-EDU-01:3'
          AND captured->>'mode' IN ('independent','assisted')
          AND (owner_id,installation,learning_session)=
            ('6855d7d4-12b0-49db-a09c-f3f6b35a2d3d'::uuid,
             '35a55b55-ab3e-4e32-a375-843ea602bdae'::uuid,
             'c1ced769-165e-49c4-89fd-3390ef970153'::uuid)))
      AND ielts_r04_study.valid_event(event_doc),false))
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
    or (captured->>'activity_ref' is distinct from
      (case when kind = 'ITEM_ASSESSED' then 'EX-AUTH-VOC-EDU-01:3' else 'VOC-AUTH-EDU-001' end)
      AND not coalesce(captured->>'client'='p06-7-chat-review-v1'
        AND captured->>'activity_ref'=event_doc #>> '{source,item_id}',false))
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
      or (intro #>> '{observation,session_id}' = learning_session::text
          AND NOT coalesce(session_user='ielts_r04_ingress'
            AND captured->>'client'='p06-7-chat-review-v1'
            AND ielts_r04_study.valid_event(event_doc)
            AND (intro #>> '{observation,local_date}')::date < (captured->>'local_date')::date,false))
      or (captured->>'client'='p06-7-chat-review-v1' AND NOT coalesce(
          (intro #>> '{observation,local_date}')::date < (captured->>'local_date')::date,false)))) then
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
$function$;
RESET ROLE;
REVOKE CREATE ON SCHEMA ielts_p063_private FROM ielts_p063_authority;
REVOKE ielts_p063_authority FROM postgres;
GRANT ielts_p065_executor TO postgres WITH INHERIT FALSE, SET TRUE;
GRANT CREATE ON SCHEMA ielts_p065_private TO ielts_p065_executor;
SET LOCAL ROLE ielts_p065_executor;
CREATE OR REPLACE FUNCTION ielts_p065_private.serialize_capture()
 RETURNS trigger
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'pg_catalog', 'pg_temp'
AS $function$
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
    IF new.record #>> '{observation,client}'='p06-7-chat-review-v1' AND NOT EXISTS (
      SELECT FROM learner_private.learner_profiles p WHERE p.learner_id=new.owner_id
        AND (new.record #>> '{event,expected_revision}')::bigint BETWEEN p.revision AND p.revision+29
    ) THEN RAISE EXCEPTION 'STUDY_CAPTURE_REVISION_CHANGED' USING ERRCODE='42501'; END IF;
    IF new.record #>> '{observation,client}'='p06-7-chat-review-v1'
      AND new.record #>> '{event,event_type}'='ITEM_ASSESSED'
      AND NOT EXISTS (SELECT FROM learner_private.learner_profiles p
          WHERE p.learner_id=new.owner_id
          AND p.revision=(new.record #>> '{event,expected_revision}')::bigint)
    THEN RAISE EXCEPTION 'STUDY_ASSESSMENT_REVISION_CHANGED' USING ERRCODE='42501'; END IF;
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
$function$;
RESET ROLE;
REVOKE CREATE ON SCHEMA ielts_p065_private FROM ielts_p065_executor;
REVOKE ielts_p065_executor FROM postgres;
-- An exact repeat retains the original observation identity; a distinct
-- assessment for this hosted item/day must not silently create a second proof.
CREATE UNIQUE INDEX hosted_c1_assessment_daily_identity
 ON ielts_p063_private.attestations
 (installation_id,owner_id,(record #>> '{event,payload,entry_key}'),(record #>> '{event,local_date}'))
 WHERE record #>> '{observation,client}'='p06-7-chat-review-v1'
 AND record #>> '{event,event_type}'='ITEM_ASSESSED';

DO $verify$
DECLARE c record; e jsonb; payload jsonb; outcome text; assistance text;
BEGIN
 FOR c IN SELECT * FROM ielts_r04_study.catalog LOOP
  e:=jsonb_build_object('source',c.source,'policy_version','learning-policy-v1','contract_version',1,
    'event_type','ITEM_INTRODUCED','payload',c.introduction);
  IF NOT ielts_r04_study.valid_event(e) OR NOT ielts_r04_study.valid_event(
    e||jsonb_build_object('event_type','ITEM_REENCOUNTERED','payload',
      jsonb_build_object('entry_key',c.introduction->>'entry_key','evidence_type','authored-reencounter')))
  THEN RAISE EXCEPTION 'C1_LEXICAL_REGRESSION'; END IF;
  FOR outcome,assistance IN SELECT * FROM (VALUES ('recalled','none'),('assisted','hint'),('failed','none'),('failed','hint')) x LOOP
   payload:=jsonb_build_object('entry_key',c.introduction->>'entry_key','outcome',outcome,'assistance',assistance,
     'new_context',false,'assessment_kind','review','evidence','p06-3-authored-exact-form-v1');
   e:=e||jsonb_build_object('event_type','ITEM_ASSESSED','payload',payload);
   IF ielts_r04_study.valid_event(e) IS DISTINCT FROM (c.item_id='VOC-AUTH-EDU-001')
   OR ielts_r04_study.valid_event(jsonb_set(e,'{payload,new_context}','true'))
   OR ielts_r04_study.valid_event(jsonb_set(e,'{payload,outcome}','"productive"'))
   OR ielts_r04_study.valid_event(jsonb_set(e,'{payload,entry_key}','"forged"'))
   OR ielts_r04_study.valid_event(jsonb_set(e,'{event_type}','"ERROR_OBSERVED"'))
   THEN RAISE EXCEPTION 'C1_EVENT_SCOPE_REGRESSION'; END IF;
  END LOOP;
 END LOOP;
 IF (SELECT count(*) FROM ielts_r04_study.catalog)<>29
 OR (SELECT revision FROM learner_private.learner_profiles WHERE learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d')<>19
 OR (SELECT count(*) FROM learner_private.learning_events WHERE learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d')<>19
 OR has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
 OR has_schema_privilege('authenticated','ielts_r04_study','USAGE')
 OR has_function_privilege('authenticated','ielts_r04_study.proofs(uuid,uuid,uuid,uuid,bigint,jsonb,boolean)','EXECUTE')
 OR EXISTS (SELECT FROM pg_roles WHERE rolname IN ('ielts_p063_authority','ielts_p065_executor') AND pg_has_role('postgres',oid,'SET'))
 OR has_schema_privilege('ielts_p063_authority','ielts_p063_private','CREATE')
 OR has_schema_privilege('ielts_p065_executor','ielts_p065_private','CREATE')
 THEN RAISE EXCEPTION 'C1_POSTCONDITION'; END IF;
END $verify$;
