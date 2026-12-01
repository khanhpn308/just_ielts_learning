-- Read-only catalog and data baseline audit for the isolated synthetic pilot.
-- Run before and after an independently authorized rollback rehearsal.
-- PASS is evidence of baseline compatibility, not proof that a rehearsal ran.
WITH gates AS (
 SELECT
  to_regnamespace('ielts_r04_approval') IS NULL AS approval_schema_absent,
  NOT EXISTS(SELECT FROM pg_roles WHERE rolname='ielts_r04_operator') AS operator_role_absent,
  EXISTS (SELECT FROM pg_proc WHERE oid=to_regprocedure('ielts_p064_private.request_v1(jsonb,text,jsonb)')
   AND md5(prosrc)='21b485951b70d23f9afaf28337cdf033'
   AND pg_get_userbyid(proowner)='ielts_p064_authority' AND prosecdef
   AND proacl::text='{ielts_p064_authority=X/ielts_p064_authority,ielts_p064_save=X/ielts_p064_authority,ielts_p064_settings=X/ielts_p064_authority,ielts_p065_executor=X/ielts_p064_authority}'
   AND proconfig=ARRAY['search_path=pg_catalog, pg_temp','lock_timeout=750ms']) AS p064_baseline,
  EXISTS (SELECT FROM pg_proc WHERE oid=to_regprocedure('ielts_p065_private.request_v1(jsonb,text,jsonb)')
   AND md5(prosrc)='9d5e2c4f26056e2a5b3e5ad0d30ad83b'
   AND pg_get_userbyid(proowner)='ielts_p065_executor' AND prosecdef
   AND proacl::text='{ielts_p065_executor=X/ielts_p065_executor,ielts_p064_save=X/ielts_p065_executor}'
   AND proconfig=ARRAY['search_path=pg_catalog, pg_temp','lock_timeout=750ms','TimeZone=UTC']) AS p065_baseline,
  NOT EXISTS (SELECT FROM (VALUES ('ielts_p064_authority','ielts_p064_private'),('ielts_p065_executor','ielts_p065_private')) v(role_name,schema_name)
    WHERE pg_has_role('postgres',role_name,'SET') OR pg_has_role('postgres',role_name,'USAGE')
      OR has_schema_privilege(role_name,schema_name,'CREATE')
      OR (SELECT count(*) FROM pg_auth_members WHERE member='postgres'::regrole AND roleid=role_name::regrole)<>1
      OR NOT EXISTS(SELECT FROM pg_auth_members WHERE member='postgres'::regrole AND roleid=role_name::regrole
         AND grantor='supabase_admin'::regrole AND admin_option AND NOT inherit_option AND NOT set_option)) AS original_role_boundaries,
  (SELECT count(*) FROM ielts_p063_private.contexts)=1
   AND (SELECT count(*) FROM ielts_p064_private.enrollments)=1
   AND (SELECT count(*) FROM learner_private.source_refs)=1 AS enrollment_counts,
  (SELECT count(*) FROM learner_private.learner_profiles)=1
   AND coalesce((SELECT bool_and(revision=0) FROM learner_private.learner_profiles),false)
   AND NOT EXISTS(SELECT FROM learner_private.learning_events)
   AND NOT EXISTS(SELECT FROM learner_private.study_sessions)
   AND NOT EXISTS(SELECT FROM ielts_p064_private.grants)
   AND NOT EXISTS(SELECT FROM ielts_p064_private.consent)
   AND NOT EXISTS(SELECT FROM ielts_p063_private.attestations)
   AND NOT EXISTS(SELECT FROM ielts_p065_private.manifests) AS empty_learning_baseline,
  NOT EXISTS(SELECT FROM ielts_p065_private.lab_owners)
   AND NOT EXISTS(SELECT FROM ielts_p03_private.synthetic_permissions WHERE can_write)
   AND NOT has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE') AS writer_closed,
  (SELECT count(*) FROM ielts_p05_private.read_permits)=5 AS read_permit_count,
  (SELECT count(*)=15 AND bool_and(c.relrowsecurity AND c.relforcerowsecurity)
   FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
   WHERE n.nspname IN ('ielts_p063_private','ielts_p064_private','ielts_p065_private')
    AND c.relkind='r') AS private_rls_intact
)
SELECT gates.*,
 CASE WHEN approval_schema_absent AND operator_role_absent AND p064_baseline AND p065_baseline AND original_role_boundaries
  AND enrollment_counts AND empty_learning_baseline AND writer_closed AND read_permit_count AND private_rls_intact
 THEN 'BASELINE_MATCH' ELSE 'BASELINE_MISMATCH' END AS result
FROM gates;
