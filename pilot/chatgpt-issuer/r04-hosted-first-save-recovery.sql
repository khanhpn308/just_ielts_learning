-- A07 pre-registration recovery. Default to rollback for owner review.
BEGIN;
SET LOCAL search_path = pg_catalog, pg_temp;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';

DO $gate$
BEGIN
 IF current_user <> 'postgres' OR session_user <> 'postgres'
 OR (SELECT count(*) FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p064_authority'::regrole)<>1
 OR NOT EXISTS(SELECT FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p064_authority'::regrole
      AND grantor='supabase_admin'::regrole AND admin_option AND NOT inherit_option AND NOT set_option)
 OR has_schema_privilege('ielts_p064_authority','ielts_p064_private','CREATE')
 OR NOT EXISTS(SELECT FROM pg_proc WHERE oid='ielts_p064_private.request_v1(jsonb,text,jsonb)'::regprocedure
      AND md5(prosrc)='9060b4b1b1039f1225607c88aa6d4f2e' AND proowner='ielts_p064_authority'::regrole AND prosecdef)
 OR NOT EXISTS(SELECT FROM pg_proc WHERE oid='ielts_p065_private.request_v1(jsonb,text,jsonb)'::regprocedure
      AND md5(prosrc)='1181b7aea53e5528c6d5a5b6a4d83980' AND proowner='ielts_p065_executor'::regrole AND prosecdef)
 THEN RAISE EXCEPTION 'R04_RECOVERY_WRITER_BASELINE_MISMATCH'; END IF;
END
$gate$;

-- The new, claimed approval records the recovery lineage. The old approval
-- identifies the frozen opening and evidence and cannot authorize a write.
CREATE FUNCTION ielts_r04_approval.recovered_evidence_v1(
 p_scope jsonb, p_grant uuid, p_manifest jsonb, p_event uuid, p_previous_auth text
) RETURNS boolean LANGUAGE sql VOLATILE SECURITY DEFINER SET search_path=pg_catalog,pg_temp
AS $recovery$
 SELECT EXISTS (
   SELECT FROM ielts_r04_approval.approvals fresh
   JOIN ielts_r04_approval.approvals prior
     ON prior.approval_id=(fresh.request_body #>> '{opening,recovery_approval_id}')::uuid
   WHERE fresh.grant_id=p_grant
     AND fresh.scope=p_scope
     AND fresh.consumed_xid=pg_current_xact_id_if_assigned()
     AND fresh.expires_at>clock_timestamp()
     AND fresh.approved_revision=0 AND prior.approved_revision=0
     AND prior.consumed_xid IS NULL AND prior.expires_at<=fresh.approved_at
     AND prior.scope->>'auth_session_id'=p_previous_auth
     AND fresh.scope->>'auth_session_id'<>p_previous_auth
     AND fresh.scope-ARRAY['auth_session_id','jwt_expiry']=prior.scope-ARRAY['auth_session_id','jwt_expiry']
     AND fresh.request_body->'manifest'=p_manifest
     AND p_manifest->'required_event_ids'->>1=p_event::text
     AND jsonb_array_length(p_manifest->'required_event_ids')=2
     AND p_manifest->>'action_id'<>prior.request_body #>> '{manifest,action_id}'
     AND p_manifest-'action_id'=(prior.request_body->'manifest')-'action_id'
     AND (fresh.request_body->'opening')-'recovery_approval_id'=prior.request_body->'opening'
     AND fresh.request_body->'expected_activity_revision'=prior.request_body->'expected_activity_revision'
     AND fresh.request_body->'expected_activity_digest'=prior.request_body->'expected_activity_digest'
 )
$recovery$;
REVOKE ALL ON FUNCTION ielts_r04_approval.recovered_evidence_v1(jsonb,uuid,jsonb,uuid,text)
 FROM PUBLIC, anon, authenticated, service_role, ielts_r04_operator, ielts_r04_ingress,
      ielts_r04_save, ielts_p063_ingress, ielts_p064_save, ielts_p064_settings, ielts_p065_executor;
GRANT EXECUTE ON FUNCTION ielts_r04_approval.recovered_evidence_v1(jsonb,uuid,jsonb,uuid,text)
 TO ielts_p064_authority;

GRANT ielts_p064_authority TO postgres WITH INHERIT FALSE, SET TRUE;
GRANT CREATE ON SCHEMA ielts_p064_private TO ielts_p064_authority;
SET LOCAL ROLE ielts_p064_authority;
DO $patch$
DECLARE
 target constant regprocedure := 'ielts_p064_private.request_v1(jsonb,text,jsonb)'::regprocedure;
 original text;
 metadata jsonb;
 anchor constant text := $old$or proof.record #>> '{observation,auth_session_id}' is distinct from auth_id::text$old$;
 replacement constant text := $new$or (proof.record #>> '{observation,auth_session_id}' is distinct from auth_id::text
               and not (
                 scope->>'resource' = 'urn:ielts:r04:hosted-pilot' and mode = 'manual'
                 and checkpoint is null and profile.revision = 0 and ordinal = 2
                 and event->>'event_type' = 'ITEM_INTRODUCED'
                 and (operation = 'check_submission' or not exists (
                   select from ielts_p064_private.grants g where g.learner_id = owner))
                 and ielts_r04_approval.recovered_evidence_v1(scope,grant_id,manifest,
                   (event->>'event_id')::uuid,proof.record #>> '{observation,auth_session_id}')
               ))$new$;
BEGIN
 SELECT pg_get_functiondef(oid), jsonb_build_array(proowner,proacl,proconfig,prosecdef,provolatile,proparallel)
 INTO STRICT original,metadata FROM pg_proc WHERE oid=target;
 IF length(original)-length(replace(original,anchor,''))<>length(anchor)
 THEN RAISE EXCEPTION 'R04_RECOVERY_EVIDENCE_ANCHOR_MISMATCH'; END IF;
 EXECUTE replace(original,anchor,replacement);
 IF NOT EXISTS(SELECT FROM pg_proc WHERE oid=target
      AND jsonb_build_array(proowner,proacl,proconfig,prosecdef,provolatile,proparallel)=metadata)
 THEN RAISE EXCEPTION 'R04_RECOVERY_METADATA_CHANGED'; END IF;
END
$patch$;
RESET ROLE;
REVOKE CREATE ON SCHEMA ielts_p064_private FROM ielts_p064_authority;
REVOKE ielts_p064_authority FROM postgres;

SELECT 'R04_HOSTED_FIRST_SAVE_RECOVERY_CHECKED' AS result;
ROLLBACK;
