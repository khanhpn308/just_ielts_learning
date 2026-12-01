-- A07 combined hosted security candidate. Review the complete file before running.
-- Default is rollback. Writer stays closed even if the reviewed transaction commits.
BEGIN;
SET LOCAL search_path = pg_catalog, pg_temp;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
DO $gate$
BEGIN
 IF current_user <> 'postgres' OR session_user <> 'postgres'
 OR (SELECT count(*) FROM learner_private.learner_profiles)<>1
 OR NOT EXISTS(SELECT FROM learner_private.learner_profiles WHERE learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' AND revision=0 AND timezone='Asia/Ho_Chi_Minh')
 OR (SELECT count(*) FROM ielts_p063_private.contexts)<>1
 OR (SELECT count(*) FROM ielts_p064_private.enrollments)<>1
 OR NOT EXISTS (SELECT FROM ielts_p063_private.contexts c JOIN ielts_p064_private.enrollments e ON (e.learner_id,e.installation_id)=(c.owner_id,c.installation_id) WHERE c.owner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' AND c.installation_id='35a55b55-ab3e-4e32-a375-843ea602bdae' AND c.session_id='c1ced769-165e-49c4-89fd-3390ef970153' AND c.ingress='ielts_r04_ingress' AND c.timezone='Asia/Ho_Chi_Minh' AND e.settings_login='ielts_r04_settings_disabled' AND e.save_login='ielts_r04_save' AND e.resource='urn:ielts:r04:hosted-pilot' AND e.client='r04-native-qualification-v1')
 OR EXISTS(SELECT FROM ielts_p065_private.lab_owners)
 OR EXISTS(SELECT FROM ielts_p064_private.grants)
 OR EXISTS(SELECT FROM ielts_p064_private.consent)
 OR EXISTS(SELECT FROM ielts_p065_private.manifests)
 OR EXISTS(SELECT FROM learner_private.learning_events)
 OR EXISTS(SELECT FROM learner_private.study_sessions)
 OR EXISTS(SELECT FROM ielts_p03_private.synthetic_permissions WHERE can_write)
 OR has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
 THEN RAISE EXCEPTION 'R04_SESSION_DEPLOYMENT_BASELINE'; END IF;
 IF NOT EXISTS(SELECT FROM pg_proc WHERE oid=to_regprocedure('ielts_p064_private.request_v1(jsonb,text,jsonb)') AND md5(prosrc)='21b485951b70d23f9afaf28337cdf033' AND pg_get_userbyid(proowner)='ielts_p064_authority' AND prosecdef AND proacl::text='{ielts_p064_authority=X/ielts_p064_authority,ielts_p064_save=X/ielts_p064_authority,ielts_p064_settings=X/ielts_p064_authority,ielts_p065_executor=X/ielts_p064_authority}' AND proconfig=ARRAY['search_path=pg_catalog, pg_temp','lock_timeout=750ms'])
 OR pg_has_role('postgres','ielts_p064_authority','SET') OR pg_has_role('postgres','ielts_p064_authority','USAGE')
 OR has_schema_privilege('ielts_p064_authority','ielts_p064_private','CREATE')
 OR (SELECT count(*) FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p064_authority'::regrole)<>1
 OR NOT EXISTS(SELECT FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p064_authority'::regrole AND grantor='supabase_admin'::regrole AND admin_option AND NOT inherit_option AND NOT set_option)
 THEN RAISE EXCEPTION 'R04_SESSION_DEPLOYMENT_BEFORE_IELTS_P064_PRIVATE'; END IF;
 IF NOT EXISTS(SELECT FROM pg_proc WHERE oid=to_regprocedure('ielts_p065_private.request_v1(jsonb,text,jsonb)') AND md5(prosrc)='9d5e2c4f26056e2a5b3e5ad0d30ad83b' AND pg_get_userbyid(proowner)='ielts_p065_executor' AND prosecdef AND proacl::text='{ielts_p065_executor=X/ielts_p065_executor,ielts_p064_save=X/ielts_p065_executor}' AND proconfig=ARRAY['search_path=pg_catalog, pg_temp','lock_timeout=750ms','TimeZone=UTC'])
 OR pg_has_role('postgres','ielts_p065_executor','SET') OR pg_has_role('postgres','ielts_p065_executor','USAGE')
 OR has_schema_privilege('ielts_p065_executor','ielts_p065_private','CREATE')
 OR (SELECT count(*) FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p065_executor'::regrole)<>1
 OR NOT EXISTS(SELECT FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p065_executor'::regrole AND grantor='supabase_admin'::regrole AND admin_option AND NOT inherit_option AND NOT set_option)
 THEN RAISE EXCEPTION 'R04_SESSION_DEPLOYMENT_BEFORE_IELTS_P065_PRIVATE'; END IF;
END
$gate$;
DO $pilot$
BEGIN
 IF to_regnamespace('ielts_r04_approval') IS NOT NULL
 OR EXISTS(SELECT FROM pg_roles WHERE rolname IN ('ielts_r04_operator','ielts_r04_settings','ielts_r04_settings_disabled'))
 OR EXISTS(SELECT FROM ielts_p063_private.attestations)
 OR (SELECT count(*) FROM learner_private.source_refs)<>1
 OR NOT EXISTS(SELECT FROM learner_private.source_refs
   WHERE learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' AND source_ref_id='17921e8a-3fca-4d97-aad8-08d23edae6d9'
     AND commit_sha='6d94fba4447b42eda8d2b9a782525a875258db16' AND repository='khanhpn308/just_ielts_learning'
     AND ref_kind='corpus' AND verification='verified' AND source_path='knowledge/vocabulary/topics/education_and_learning.json'
     AND source_id='VOC-AUTH-EDU-001' AND item_id='VOC-AUTH-EDU-001' AND unit_key='EVU-ADV-U001')
 OR (SELECT count(*) FROM ielts_p05_private.read_permits)<>5
 OR (SELECT count(*) FROM ielts_p05_private.read_permits WHERE learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d'
      AND operation IN ('get_my_profile','get_progress_summary','get_session_summary','get_item_state','get_event_receipt')
      AND NOT allow_large_page)<>5
 OR NOT EXISTS(SELECT FROM ielts_p03_private.synthetic_permissions
      WHERE learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' AND can_read_receipts AND NOT can_write)
 OR NOT has_function_privilege('authenticated','ielts_p05_api.retrieve_v1(json)','EXECUTE')
 THEN RAISE EXCEPTION 'R04_SECURITY_PILOT_BASELINE'; END IF;
END
$pilot$;

CREATE SCHEMA ielts_r04_approval AUTHORIZATION postgres;
REVOKE ALL ON SCHEMA ielts_r04_approval FROM PUBLIC,anon,authenticated,service_role,ielts_p063_ingress,ielts_p064_save,ielts_p064_settings;
CREATE TABLE ielts_r04_approval.approvals (
 approval_id uuid PRIMARY KEY,
 grant_id uuid NOT NULL UNIQUE,
 scope jsonb NOT NULL,
 request_body jsonb NOT NULL,
 approved_revision bigint NOT NULL CHECK (approved_revision>=0),
 approved_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 expires_at timestamptz NOT NULL,
 consumed_xid xid8,
 CHECK (expires_at>approved_at AND expires_at<=approved_at+interval '5 minutes'),
 CHECK ((jsonb_typeof(scope)='object' AND jsonb_typeof(request_body)='object'
   AND request_body #>> '{confirmation,id}'=approval_id::text
   AND request_body->>'grant_id'=grant_id::text
   AND request_body #>> '{confirmation,decision}'='approved'
   AND request_body #>> '{confirmation,proposal_digest}' ~ '^[0-9a-f]{64}$'
   AND request_body #>> '{manifest,mode}'='manual'
   AND request_body #>> '{manifest,consent_basis}'='explicit'
   AND request_body #>> '{manifest,initial_owner_revision}'=approved_revision::text
   AND request_body #>> '{manifest,action_id}'=request_body #>> '{action,id}'
   AND request_body #>> '{manifest,owner_id}'=scope->>'owner_id'
   AND request_body #>> '{manifest,installation_id}'=scope->>'installation_id'
   AND request_body #>> '{manifest,session_id}'=request_body->>'session_id'
   AND request_body #>> '{manifest,resource}'=scope->>'resource'
   AND scope->>'resource'='urn:ielts:r04:hosted-pilot'
   AND scope->>'client'='r04-native-qualification-v1'
   AND octet_length(request_body::text)<=2097152) IS TRUE)
);
ALTER TABLE ielts_r04_approval.approvals ENABLE ROW LEVEL SECURITY;
ALTER TABLE ielts_r04_approval.approvals FORCE ROW LEVEL SECURITY;
CREATE POLICY operator_only ON ielts_r04_approval.approvals FOR ALL TO postgres USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE ielts_r04_approval.approvals FROM PUBLIC,anon,authenticated,service_role,ielts_p063_ingress,ielts_p064_save,ielts_p064_settings,ielts_p064_authority,ielts_p065_executor;
GRANT USAGE ON SCHEMA ielts_r04_approval TO ielts_p064_authority,ielts_p065_executor;

-- Only P065's existing executor can claim, after its native identity check
-- and learner revision lock. No public/API callable approval-creation helper.
CREATE FUNCTION ielts_r04_approval.claim_v1(p_scope jsonb,p_body jsonb,p_revision bigint)
RETURNS boolean LANGUAGE plpgsql VOLATILE SECURITY DEFINER SET search_path=pg_catalog,pg_temp
AS $claim$
DECLARE claimed integer;
BEGIN
 UPDATE ielts_r04_approval.approvals a SET consumed_xid=pg_current_xact_id()
 WHERE a.approval_id::text=p_body #>> '{confirmation,id}'
   AND a.grant_id::text=p_body->>'grant_id'
   AND a.scope=p_scope AND a.request_body=p_body
   AND a.approved_revision=p_revision AND a.consumed_xid IS NULL
   AND a.approved_at<=clock_timestamp() AND a.expires_at>clock_timestamp()
   AND coalesce((p_scope->>'jwt_expiry')::bigint>extract(epoch FROM clock_timestamp()),false);
 GET DIAGNOSTICS claimed=ROW_COUNT;
 RETURN claimed=1;
END
$claim$;

-- P064 may issue a grant only in the SAME transaction as a successful claim.
-- P065 strips the two activity-binding fields from the nested P064 request.
CREATE FUNCTION ielts_r04_approval.claimed_v1(p_scope jsonb,p_body jsonb,p_revision bigint)
RETURNS boolean LANGUAGE sql VOLATILE SECURITY DEFINER SET search_path=pg_catalog,pg_temp
AS $claimed$
 SELECT EXISTS(SELECT FROM ielts_r04_approval.approvals a
   WHERE a.approval_id::text=p_body #>> '{confirmation,id}'
     AND a.grant_id::text=p_body->>'grant_id'
     AND a.scope=p_scope
     AND a.request_body-ARRAY['expected_activity_revision','expected_activity_digest']=p_body
     AND a.approved_revision=p_revision
     AND a.consumed_xid=pg_current_xact_id_if_assigned()
     AND a.approved_at<=clock_timestamp() AND a.expires_at>clock_timestamp()
     AND coalesce((p_scope->>'jwt_expiry')::bigint>extract(epoch FROM clock_timestamp()),false))
$claimed$;
REVOKE ALL ON FUNCTION ielts_r04_approval.claim_v1(jsonb,jsonb,bigint),ielts_r04_approval.claimed_v1(jsonb,jsonb,bigint) FROM PUBLIC,anon,authenticated,service_role,ielts_p063_ingress,ielts_p064_save,ielts_p064_settings,ielts_p064_authority,ielts_p065_executor;
GRANT EXECUTE ON FUNCTION ielts_r04_approval.claim_v1(jsonb,jsonb,bigint) TO ielts_p065_executor;
GRANT EXECUTE ON FUNCTION ielts_r04_approval.claimed_v1(jsonb,jsonb,bigint) TO ielts_p064_authority;

CREATE ROLE ielts_r04_operator NOLOGIN NOINHERIT NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
GRANT USAGE ON SCHEMA ielts_r04_approval TO ielts_r04_operator;
GRANT INSERT (approval_id,grant_id,scope,request_body,approved_revision,expires_at)
 ON ielts_r04_approval.approvals TO ielts_r04_operator;
CREATE POLICY exact_pilot_insert ON ielts_r04_approval.approvals FOR INSERT TO ielts_r04_operator
 WITH CHECK (session_user='ielts_r04_operator' AND approved_revision=0 AND consumed_xid IS NULL
   AND ((scope->>'owner_id',scope->>'installation_id',request_body->>'session_id') =
     ('6855d7d4-12b0-49db-a09c-f3f6b35a2d3d','35a55b55-ab3e-4e32-a375-843ea602bdae','c1ced769-165e-49c4-89fd-3390ef970153')) IS TRUE
   AND (scope->>'jwt_expiry')::bigint > extract(epoch FROM clock_timestamp())
   AND request_body #> '{manifest,pending}' = '[]'
   AND request_body #>> '{manifest,operation}' = 'append_observations'
   AND jsonb_array_length(request_body #> '{manifest,required_event_ids}')=2
   AND jsonb_array_length(request_body #> '{manifest,batches}')=2
   AND jsonb_array_length(request_body #> '{manifest,batches,0,document,events}')=1
   AND jsonb_array_length(request_body #> '{manifest,batches,1,document,events}')=1
   AND (request_body #>> '{manifest,batches,0,document,events,0,event_type}',
        request_body #>> '{manifest,batches,0,document,events,0,policy_version}',
        request_body #>> '{manifest,batches,0,document,events,0,expected_revision}',
        request_body #>> '{manifest,batches,0,document,events,0,event_id}') =
       ('SESSION_OPENED','session-lifecycle-v1','0',request_body #>> '{manifest,required_event_ids,0}')
   AND (request_body #>> '{manifest,batches,1,document,events,0,event_type}',
        request_body #>> '{manifest,batches,1,document,events,0,policy_version}',
        request_body #>> '{manifest,batches,1,document,events,0,expected_revision}',
        request_body #>> '{manifest,batches,1,document,events,0,event_id}') =
       ('ITEM_INTRODUCED','learning-policy-v1','1',request_body #>> '{manifest,required_event_ids,1}'));

GRANT ielts_p064_authority TO postgres WITH INHERIT FALSE, SET TRUE;
GRANT CREATE ON SCHEMA ielts_p064_private TO ielts_p064_authority;
SET LOCAL ROLE ielts_p064_authority;
DO $patch$
DECLARE
 target constant regprocedure := 'ielts_p064_private.request_v1(jsonb,text,jsonb)'::regprocedure;
 patched text;
 metadata jsonb;
 part record;
 anchor text;
 replacement text;
BEGIN
 SELECT pg_get_functiondef(oid),
        jsonb_build_array(proowner,proacl,proconfig,prosecdef,provolatile,proparallel)
   INTO STRICT patched,metadata FROM pg_proc WHERE oid=target AND md5(prosrc)='21b485951b70d23f9afaf28337cdf033';
 FOR part IN SELECT * FROM (VALUES
  ($old$
begin
  if current_setting('transaction_isolation')$old$,$new$
begin
  -- R04 single-session pilot boundary; no durable approval yet.
  if session_user = 'ielts_r04_save' or scope->>'resource' = 'urn:ielts:r04:hosted-pilot' then
    if (scope->>'owner_id',scope->>'installation_id',scope->>'resource',scope->>'client',body->>'session_id')
       is distinct from ('6855d7d4-12b0-49db-a09c-f3f6b35a2d3d','35a55b55-ab3e-4e32-a375-843ea602bdae','urn:ielts:r04:hosted-pilot','r04-native-qualification-v1','c1ced769-165e-49c4-89fd-3390ef970153')
       or operation is distinct from 'snapshot' then
      raise insufficient_privilege;
    end if;
  end if;
  if current_setting('transaction_isolation')$new$),
  ($old$  insert into ielts_p064_private.grants (learner_id,grant_id,scope,action,confirmation,manifest,manifest_digest,issued_at,expires_at)$old$,$new$  if scope->>'resource' = 'urn:ielts:r04:hosted-pilot' and not ielts_r04_approval.claimed_v1(scope,body,profile.revision) then
    raise insufficient_privilege;
  end if;
  insert into ielts_p064_private.grants (learner_id,grant_id,scope,action,confirmation,manifest,manifest_digest,issued_at,expires_at)$new$)
 ) AS edits(anchor,replacement)
 LOOP
   anchor := replace(part.anchor,chr(13)||chr(10),chr(10));
   replacement := replace(part.replacement,chr(13)||chr(10),chr(10));
   IF strpos(replacement,chr(13))>0
      OR length(patched)-length(replace(patched,anchor,''))<>length(anchor)
   THEN RAISE EXCEPTION 'R04_P064_PATCH_ANCHOR'; END IF;
   patched := replace(patched,anchor,replacement);
 END LOOP;
 EXECUTE patched;
 IF NOT EXISTS(SELECT FROM pg_proc WHERE oid=target AND md5(prosrc)='771cd7d5bb9587c48f2dab95fc29d85d'
    AND jsonb_build_array(proowner,proacl,proconfig,prosecdef,provolatile,proparallel)=metadata)
 THEN RAISE EXCEPTION 'R04_P064_PATCH_POSTCONDITION'; END IF;
END
$patch$;
RESET ROLE;
REVOKE CREATE ON SCHEMA ielts_p064_private FROM ielts_p064_authority;
REVOKE ielts_p064_authority FROM postgres;

GRANT ielts_p065_executor TO postgres WITH INHERIT FALSE, SET TRUE;
GRANT CREATE ON SCHEMA ielts_p065_private TO ielts_p065_executor;
SET LOCAL ROLE ielts_p065_executor;
DO $patch$
DECLARE
 target constant regprocedure := 'ielts_p065_private.request_v1(jsonb,text,jsonb)'::regprocedure;
 patched text;
 metadata jsonb;
 part record;
 anchor text;
 replacement text;
BEGIN
 SELECT pg_get_functiondef(oid),
        jsonb_build_array(proowner,proacl,proconfig,prosecdef,provolatile,proparallel)
   INTO STRICT patched,metadata FROM pg_proc WHERE oid=target AND md5(prosrc)='9d5e2c4f26056e2a5b3e5ad0d30ad83b';
 FOR part IN SELECT * FROM (VALUES
  ($old$
begin
  if current_setting('transaction_isolation')$old$,$new$
begin
  -- R04 single-session pilot boundary; no durable approval yet.
  if session_user = 'ielts_r04_save' or scope->>'resource' = 'urn:ielts:r04:hosted-pilot' then
    if (scope->>'owner_id',scope->>'installation_id',scope->>'resource',scope->>'client',body->>'session_id')
       is distinct from ('6855d7d4-12b0-49db-a09c-f3f6b35a2d3d','35a55b55-ab3e-4e32-a375-843ea602bdae','urn:ielts:r04:hosted-pilot','r04-native-qualification-v1','c1ced769-165e-49c4-89fd-3390ef970153')
       or operation is distinct from 'snapshot' then
      raise insufficient_privilege;
    end if;
  end if;
  if current_setting('transaction_isolation')$new$),
  ($old$      response := ielts_p064_private.request_v1(scope,'issue',body - array['expected_activity_revision','expected_activity_digest']);
      if response->>'status' is distinct from 'AUTHORIZED_PENDING' then return response; end if;$old$,$new$      if scope->>'resource' = 'urn:ielts:r04:hosted-pilot' and not ielts_r04_approval.claim_v1(scope,body,profile.revision) then
        raise insufficient_privilege;
      end if;
      response := ielts_p064_private.request_v1(scope,'issue',body - array['expected_activity_revision','expected_activity_digest']);
      if response->>'status' is distinct from 'AUTHORIZED_PENDING' then
        if scope->>'resource' = 'urn:ielts:r04:hosted-pilot' then raise insufficient_privilege; end if;
        return response;
      end if;$new$)
 ) AS edits(anchor,replacement)
 LOOP
   anchor := replace(part.anchor,chr(13)||chr(10),chr(10));
   replacement := replace(part.replacement,chr(13)||chr(10),chr(10));
   IF strpos(replacement,chr(13))>0
      OR length(patched)-length(replace(patched,anchor,''))<>length(anchor)
   THEN RAISE EXCEPTION 'R04_P065_PATCH_ANCHOR'; END IF;
   patched := replace(patched,anchor,replacement);
 END LOOP;
 EXECUTE patched;
 IF NOT EXISTS(SELECT FROM pg_proc WHERE oid=target AND md5(prosrc)='2076cd9d08400e0563b94a55978ef718'
    AND jsonb_build_array(proowner,proacl,proconfig,prosecdef,provolatile,proparallel)=metadata)
 THEN RAISE EXCEPTION 'R04_P065_PATCH_POSTCONDITION'; END IF;
END
$patch$;
RESET ROLE;
REVOKE CREATE ON SCHEMA ielts_p065_private FROM ielts_p065_executor;
REVOKE ielts_p065_executor FROM postgres;

DO $gate$
BEGIN
 IF current_user <> 'postgres' OR session_user <> 'postgres'
 OR (SELECT count(*) FROM learner_private.learner_profiles)<>1
 OR NOT EXISTS(SELECT FROM learner_private.learner_profiles WHERE learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' AND revision=0 AND timezone='Asia/Ho_Chi_Minh')
 OR (SELECT count(*) FROM ielts_p063_private.contexts)<>1
 OR (SELECT count(*) FROM ielts_p064_private.enrollments)<>1
 OR NOT EXISTS (SELECT FROM ielts_p063_private.contexts c JOIN ielts_p064_private.enrollments e ON (e.learner_id,e.installation_id)=(c.owner_id,c.installation_id) WHERE c.owner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' AND c.installation_id='35a55b55-ab3e-4e32-a375-843ea602bdae' AND c.session_id='c1ced769-165e-49c4-89fd-3390ef970153' AND c.ingress='ielts_r04_ingress' AND c.timezone='Asia/Ho_Chi_Minh' AND e.settings_login='ielts_r04_settings_disabled' AND e.save_login='ielts_r04_save' AND e.resource='urn:ielts:r04:hosted-pilot' AND e.client='r04-native-qualification-v1')
 OR EXISTS(SELECT FROM ielts_p065_private.lab_owners)
 OR EXISTS(SELECT FROM ielts_p064_private.grants)
 OR EXISTS(SELECT FROM ielts_p064_private.consent)
 OR EXISTS(SELECT FROM ielts_p065_private.manifests)
 OR EXISTS(SELECT FROM learner_private.learning_events)
 OR EXISTS(SELECT FROM learner_private.study_sessions)
 OR EXISTS(SELECT FROM ielts_p03_private.synthetic_permissions WHERE can_write)
 OR has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
 THEN RAISE EXCEPTION 'R04_SESSION_DEPLOYMENT_BASELINE'; END IF;
 IF NOT EXISTS(SELECT FROM pg_proc WHERE oid=to_regprocedure('ielts_p064_private.request_v1(jsonb,text,jsonb)') AND md5(prosrc)='771cd7d5bb9587c48f2dab95fc29d85d' AND pg_get_userbyid(proowner)='ielts_p064_authority' AND prosecdef AND proacl::text='{ielts_p064_authority=X/ielts_p064_authority,ielts_p064_save=X/ielts_p064_authority,ielts_p064_settings=X/ielts_p064_authority,ielts_p065_executor=X/ielts_p064_authority}' AND proconfig=ARRAY['search_path=pg_catalog, pg_temp','lock_timeout=750ms'])
 OR pg_has_role('postgres','ielts_p064_authority','SET') OR pg_has_role('postgres','ielts_p064_authority','USAGE')
 OR has_schema_privilege('ielts_p064_authority','ielts_p064_private','CREATE')
 OR (SELECT count(*) FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p064_authority'::regrole)<>1
 OR NOT EXISTS(SELECT FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p064_authority'::regrole AND grantor='supabase_admin'::regrole AND admin_option AND NOT inherit_option AND NOT set_option)
 THEN RAISE EXCEPTION 'R04_SESSION_SECURITY_AFTER_IELTS_P064_PRIVATE'; END IF;
 IF NOT EXISTS(SELECT FROM pg_proc WHERE oid=to_regprocedure('ielts_p065_private.request_v1(jsonb,text,jsonb)') AND md5(prosrc)='2076cd9d08400e0563b94a55978ef718' AND pg_get_userbyid(proowner)='ielts_p065_executor' AND prosecdef AND proacl::text='{ielts_p065_executor=X/ielts_p065_executor,ielts_p064_save=X/ielts_p065_executor}' AND proconfig=ARRAY['search_path=pg_catalog, pg_temp','lock_timeout=750ms','TimeZone=UTC'])
 OR pg_has_role('postgres','ielts_p065_executor','SET') OR pg_has_role('postgres','ielts_p065_executor','USAGE')
 OR has_schema_privilege('ielts_p065_executor','ielts_p065_private','CREATE')
 OR (SELECT count(*) FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p065_executor'::regrole)<>1
 OR NOT EXISTS(SELECT FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p065_executor'::regrole AND grantor='supabase_admin'::regrole AND admin_option AND NOT inherit_option AND NOT set_option)
 THEN RAISE EXCEPTION 'R04_SESSION_SECURITY_AFTER_IELTS_P065_PRIVATE'; END IF;
END
$gate$;
DO $approval_acl$
BEGIN
 IF NOT EXISTS(SELECT FROM pg_namespace WHERE nspname='ielts_r04_approval' AND nspowner='postgres'::regrole)
 OR NOT EXISTS(SELECT FROM pg_class WHERE oid='ielts_r04_approval.approvals'::regclass
     AND relowner='postgres'::regrole AND relrowsecurity AND relforcerowsecurity)
 OR (SELECT count(*) FROM pg_policies WHERE schemaname='ielts_r04_approval' AND tablename='approvals')<>2
 OR NOT EXISTS(SELECT FROM pg_policies WHERE schemaname='ielts_r04_approval' AND tablename='approvals'
     AND policyname='operator_only' AND roles=ARRAY['postgres']::name[] AND cmd='ALL' AND qual='true' AND with_check='true')
 OR NOT EXISTS(SELECT FROM pg_policy WHERE polrelid='ielts_r04_approval.approvals'::regclass
     AND polname='exact_pilot_insert' AND polroles=ARRAY['ielts_r04_operator'::regrole::oid] AND polcmd='a'
     AND polpermissive AND polqual IS NULL
     AND md5(pg_get_expr(polwithcheck,polrelid))='33dcb8537e67a9dbbb31d6e71146a7f9')
 OR EXISTS(SELECT FROM pg_namespace n, LATERAL aclexplode(n.nspacl) a
     WHERE n.nspname='ielts_r04_approval' AND a.grantee=0)
 OR EXISTS(SELECT FROM pg_class c, LATERAL aclexplode(c.relacl) a
     WHERE c.oid='ielts_r04_approval.approvals'::regclass AND a.grantee=0)
 OR EXISTS(SELECT FROM pg_attribute c, LATERAL aclexplode(c.attacl) a
     WHERE c.attrelid='ielts_r04_approval.approvals'::regclass AND a.grantee=0)
 OR EXISTS(SELECT FROM pg_roles r WHERE rolname IN ('anon','authenticated','service_role','ielts_p063_ingress',
     'ielts_p064_save','ielts_p064_settings','ielts_r04_ingress','ielts_r04_save','ielts_p064_authority','ielts_p065_executor')
     AND (has_table_privilege(r.oid,'ielts_r04_approval.approvals','SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
          OR has_any_column_privilege(r.oid,'ielts_r04_approval.approvals','SELECT,INSERT,UPDATE,REFERENCES')))
 OR EXISTS(SELECT FROM pg_roles r WHERE rolname IN ('anon','authenticated','service_role','ielts_p063_ingress',
     'ielts_p064_save','ielts_p064_settings','ielts_r04_ingress','ielts_r04_save')
     AND has_schema_privilege(r.oid,'ielts_r04_approval','USAGE,CREATE'))
 OR NOT EXISTS(SELECT FROM pg_roles r WHERE r.rolname='ielts_r04_operator'
     AND r.rolcanlogin=false AND NOT (r.rolinherit OR r.rolsuper OR r.rolbypassrls OR r.rolcreaterole OR r.rolcreatedb OR r.rolreplication)
     AND NOT EXISTS(SELECT FROM pg_auth_members WHERE member=r.oid)
     AND has_schema_privilege(r.oid,'ielts_r04_approval','USAGE') AND NOT has_schema_privilege(r.oid,'ielts_r04_approval','CREATE')
     AND NOT has_table_privilege(r.oid,'ielts_r04_approval.approvals','SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
     AND NOT has_any_column_privilege(r.oid,'ielts_r04_approval.approvals','SELECT,UPDATE,REFERENCES')
     AND (SELECT array_agg(attname::text ORDER BY attname::text COLLATE "C") FROM pg_attribute
       WHERE attrelid='ielts_r04_approval.approvals'::regclass AND attnum>0 AND NOT attisdropped
         AND has_column_privilege(r.oid,attrelid,attnum,'INSERT'))
         = ARRAY['approval_id','approved_revision','expires_at','grant_id','request_body','scope']
     AND NOT has_schema_privilege(r.oid,'learner_private','USAGE,CREATE'))
 OR (SELECT count(*) FROM pg_proc WHERE pronamespace='ielts_r04_approval'::regnamespace)<>2
 OR EXISTS(SELECT FROM (VALUES ('claim_v1','ielts_p065_executor','1085989224481b57057a813b14a283ff'),
                       ('claimed_v1','ielts_p064_authority','3974f2c444a4546814dcc3d2cb360c9b'))
      f(name,caller,body_hash)
      WHERE NOT EXISTS (SELECT FROM pg_proc p WHERE p.oid=to_regprocedure('ielts_r04_approval.'||f.name||'(jsonb,jsonb,bigint)')
       AND p.proowner='postgres'::regrole AND p.prosecdef AND p.provolatile='v'
       AND md5(replace(p.prosrc,chr(13)||chr(10),chr(10)))=f.body_hash
       AND p.proconfig=ARRAY['search_path=pg_catalog, pg_temp']
       AND (SELECT count(*) FROM aclexplode(p.proacl))=2
       AND EXISTS(SELECT FROM aclexplode(p.proacl) a WHERE a.grantee=f.caller::regrole AND a.privilege_type='EXECUTE' AND NOT a.is_grantable)
       AND EXISTS(SELECT FROM aclexplode(p.proacl) a WHERE a.grantee='postgres'::regrole AND a.privilege_type='EXECUTE')))
 OR EXISTS(SELECT FROM ielts_r04_approval.approvals)
 THEN RAISE EXCEPTION 'R04_APPROVAL_ACL_OR_RLS_MISMATCH'; END IF;
END
$approval_acl$;
SELECT 'R04_HOSTED_SECURITY_CHECKED_WRITER_CLOSED' AS result;
ROLLBACK;
