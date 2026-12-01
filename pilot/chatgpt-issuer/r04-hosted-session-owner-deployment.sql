-- R04.7C.10 operator-controlled candidate. Snapshot only; never enable writer here.
-- Entire transaction; no persistent role membership or schema privilege changes.
BEGIN;
DO $gate$
BEGIN
 IF current_user <> 'postgres' OR session_user <> 'postgres'
 OR (SELECT count(*) FROM learner_private.learner_profiles)<>1
 OR NOT EXISTS(SELECT FROM learner_private.learner_profiles WHERE learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' AND revision=0)
 OR (SELECT count(*) FROM ielts_p063_private.contexts)<>1
 OR (SELECT count(*) FROM ielts_p064_private.enrollments)<>1
 OR NOT EXISTS (SELECT FROM ielts_p063_private.contexts c JOIN ielts_p064_private.enrollments e ON (e.learner_id,e.installation_id)=(c.owner_id,c.installation_id) WHERE c.owner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' AND c.installation_id='35a55b55-ab3e-4e32-a375-843ea602bdae' AND c.session_id='c1ced769-165e-49c4-89fd-3390ef970153' AND c.ingress='ielts_r04_ingress' AND e.save_login='ielts_r04_save' AND e.resource='urn:ielts:r04:hosted-pilot' AND e.client='r04-native-qualification-v1')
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
GRANT ielts_p064_authority TO postgres WITH INHERIT FALSE, SET TRUE;
GRANT CREATE ON SCHEMA ielts_p064_private TO ielts_p064_authority;
SET LOCAL ROLE ielts_p064_authority;
DO $patch$
DECLARE
 target regprocedure;
 signature text;
 original text;
 needle text := chr(10)||'begin'||chr(10)||'  if current_setting(''transaction_isolation'')';
 guard text := $guard$  -- R04 single-session pilot boundary; no durable approval yet.
  if session_user = 'ielts_r04_save' or scope->>'resource' = 'urn:ielts:r04:hosted-pilot' then
    if (scope->>'owner_id',scope->>'installation_id',scope->>'resource',scope->>'client',body->>'session_id')
       is distinct from ('6855d7d4-12b0-49db-a09c-f3f6b35a2d3d','35a55b55-ab3e-4e32-a375-843ea602bdae','urn:ielts:r04:hosted-pilot','r04-native-qualification-v1','c1ced769-165e-49c4-89fd-3390ef970153')
       or operation is distinct from 'snapshot' then
      raise insufficient_privilege;
    end if;
  end if;
$guard$;
 patched text;
 meta_before jsonb;
 meta_after jsonb;
BEGIN
 guard := replace(guard,chr(13)||chr(10),chr(10));
 IF strpos(guard,chr(13))>0 THEN RAISE EXCEPTION 'R04_SESSION_GUARD_LINE_ENDING'; END IF;
 FOREACH signature IN ARRAY ARRAY['ielts_p064_private.request_v1(jsonb,text,jsonb)']
 LOOP
   target := to_regprocedure(signature);
   IF target IS NULL THEN RAISE EXCEPTION 'R04_SESSION_GUARD_FUNCTION_MISSING'; END IF;
   SELECT pg_get_functiondef(oid),jsonb_build_array(proowner,proacl,proconfig,prosecdef,provolatile,proparallel)
     INTO original,meta_before FROM pg_proc WHERE oid=target;
   IF length(original)-length(replace(original,needle,''))<>length(needle)
      OR strpos(original,'R04 single-session pilot boundary')>0 THEN
     RAISE EXCEPTION 'R04_SESSION_GUARD_ANCHOR';
   END IF;
   patched := replace(original,needle,chr(10)||'begin'||chr(10)||guard||'  if current_setting(''transaction_isolation'')');
   EXECUTE patched;
   IF (SELECT md5(prosrc) FROM pg_proc WHERE oid=target) IS DISTINCT FROM 'db25ee8fd8d401f4130038241f76820f' THEN RAISE EXCEPTION 'R04_SESSION_DEPLOYMENT_BODY_MISMATCH'; END IF;
   SELECT jsonb_build_array(proowner,proacl,proconfig,prosecdef,provolatile,proparallel)
     INTO meta_after FROM pg_proc WHERE oid=target;
   IF meta_after IS DISTINCT FROM meta_before THEN RAISE EXCEPTION 'R04_SESSION_GUARD_METADATA_DRIFT'; END IF;
 END LOOP;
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
 target regprocedure;
 signature text;
 original text;
 needle text := chr(10)||'begin'||chr(10)||'  if current_setting(''transaction_isolation'')';
 guard text := $guard$  -- R04 single-session pilot boundary; no durable approval yet.
  if session_user = 'ielts_r04_save' or scope->>'resource' = 'urn:ielts:r04:hosted-pilot' then
    if (scope->>'owner_id',scope->>'installation_id',scope->>'resource',scope->>'client',body->>'session_id')
       is distinct from ('6855d7d4-12b0-49db-a09c-f3f6b35a2d3d','35a55b55-ab3e-4e32-a375-843ea602bdae','urn:ielts:r04:hosted-pilot','r04-native-qualification-v1','c1ced769-165e-49c4-89fd-3390ef970153')
       or operation is distinct from 'snapshot' then
      raise insufficient_privilege;
    end if;
  end if;
$guard$;
 patched text;
 meta_before jsonb;
 meta_after jsonb;
BEGIN
 guard := replace(guard,chr(13)||chr(10),chr(10));
 IF strpos(guard,chr(13))>0 THEN RAISE EXCEPTION 'R04_SESSION_GUARD_LINE_ENDING'; END IF;
 FOREACH signature IN ARRAY ARRAY['ielts_p065_private.request_v1(jsonb,text,jsonb)']
 LOOP
   target := to_regprocedure(signature);
   IF target IS NULL THEN RAISE EXCEPTION 'R04_SESSION_GUARD_FUNCTION_MISSING'; END IF;
   SELECT pg_get_functiondef(oid),jsonb_build_array(proowner,proacl,proconfig,prosecdef,provolatile,proparallel)
     INTO original,meta_before FROM pg_proc WHERE oid=target;
   IF length(original)-length(replace(original,needle,''))<>length(needle)
      OR strpos(original,'R04 single-session pilot boundary')>0 THEN
     RAISE EXCEPTION 'R04_SESSION_GUARD_ANCHOR';
   END IF;
   patched := replace(original,needle,chr(10)||'begin'||chr(10)||guard||'  if current_setting(''transaction_isolation'')');
   EXECUTE patched;
   IF (SELECT md5(prosrc) FROM pg_proc WHERE oid=target) IS DISTINCT FROM 'ae071a611967d9247f54715b660606a5' THEN RAISE EXCEPTION 'R04_SESSION_DEPLOYMENT_BODY_MISMATCH'; END IF;
   SELECT jsonb_build_array(proowner,proacl,proconfig,prosecdef,provolatile,proparallel)
     INTO meta_after FROM pg_proc WHERE oid=target;
   IF meta_after IS DISTINCT FROM meta_before THEN RAISE EXCEPTION 'R04_SESSION_GUARD_METADATA_DRIFT'; END IF;
 END LOOP;
END
$patch$;
RESET ROLE;
REVOKE CREATE ON SCHEMA ielts_p065_private FROM ielts_p065_executor;
REVOKE ielts_p065_executor FROM postgres;
DO $gate$
BEGIN
 IF current_user <> 'postgres' OR session_user <> 'postgres'
 OR (SELECT count(*) FROM learner_private.learner_profiles)<>1
 OR NOT EXISTS(SELECT FROM learner_private.learner_profiles WHERE learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' AND revision=0)
 OR (SELECT count(*) FROM ielts_p063_private.contexts)<>1
 OR (SELECT count(*) FROM ielts_p064_private.enrollments)<>1
 OR NOT EXISTS (SELECT FROM ielts_p063_private.contexts c JOIN ielts_p064_private.enrollments e ON (e.learner_id,e.installation_id)=(c.owner_id,c.installation_id) WHERE c.owner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' AND c.installation_id='35a55b55-ab3e-4e32-a375-843ea602bdae' AND c.session_id='c1ced769-165e-49c4-89fd-3390ef970153' AND c.ingress='ielts_r04_ingress' AND e.save_login='ielts_r04_save' AND e.resource='urn:ielts:r04:hosted-pilot' AND e.client='r04-native-qualification-v1')
 OR EXISTS(SELECT FROM ielts_p065_private.lab_owners)
 OR EXISTS(SELECT FROM ielts_p064_private.grants)
 OR EXISTS(SELECT FROM ielts_p064_private.consent)
 OR EXISTS(SELECT FROM ielts_p065_private.manifests)
 OR EXISTS(SELECT FROM learner_private.learning_events)
 OR EXISTS(SELECT FROM learner_private.study_sessions)
 OR EXISTS(SELECT FROM ielts_p03_private.synthetic_permissions WHERE can_write)
 OR has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
 THEN RAISE EXCEPTION 'R04_SESSION_DEPLOYMENT_BASELINE'; END IF;
 IF NOT EXISTS(SELECT FROM pg_proc WHERE oid=to_regprocedure('ielts_p064_private.request_v1(jsonb,text,jsonb)') AND md5(prosrc)='db25ee8fd8d401f4130038241f76820f' AND pg_get_userbyid(proowner)='ielts_p064_authority' AND prosecdef AND proacl::text='{ielts_p064_authority=X/ielts_p064_authority,ielts_p064_save=X/ielts_p064_authority,ielts_p064_settings=X/ielts_p064_authority,ielts_p065_executor=X/ielts_p064_authority}' AND proconfig=ARRAY['search_path=pg_catalog, pg_temp','lock_timeout=750ms'])
 OR pg_has_role('postgres','ielts_p064_authority','SET') OR pg_has_role('postgres','ielts_p064_authority','USAGE')
 OR has_schema_privilege('ielts_p064_authority','ielts_p064_private','CREATE')
 OR (SELECT count(*) FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p064_authority'::regrole)<>1
 OR NOT EXISTS(SELECT FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p064_authority'::regrole AND grantor='supabase_admin'::regrole AND admin_option AND NOT inherit_option AND NOT set_option)
 THEN RAISE EXCEPTION 'R04_SESSION_DEPLOYMENT_AFTER_IELTS_P064_PRIVATE'; END IF;
 IF NOT EXISTS(SELECT FROM pg_proc WHERE oid=to_regprocedure('ielts_p065_private.request_v1(jsonb,text,jsonb)') AND md5(prosrc)='ae071a611967d9247f54715b660606a5' AND pg_get_userbyid(proowner)='ielts_p065_executor' AND prosecdef AND proacl::text='{ielts_p065_executor=X/ielts_p065_executor,ielts_p064_save=X/ielts_p065_executor}' AND proconfig=ARRAY['search_path=pg_catalog, pg_temp','lock_timeout=750ms','TimeZone=UTC'])
 OR pg_has_role('postgres','ielts_p065_executor','SET') OR pg_has_role('postgres','ielts_p065_executor','USAGE')
 OR has_schema_privilege('ielts_p065_executor','ielts_p065_private','CREATE')
 OR (SELECT count(*) FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p065_executor'::regrole)<>1
 OR NOT EXISTS(SELECT FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p065_executor'::regrole AND grantor='supabase_admin'::regrole AND admin_option AND NOT inherit_option AND NOT set_option)
 THEN RAISE EXCEPTION 'R04_SESSION_DEPLOYMENT_AFTER_IELTS_P065_PRIVATE'; END IF;
END
$gate$;
COMMIT;
SELECT 'R04_HOSTED_SESSION_BOUNDARY_DEPLOYED' AS result;
