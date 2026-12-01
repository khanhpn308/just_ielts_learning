-- A07 exact synthetic writer release. Run after the combined security gate.
-- Default is rollback. Commit only through the approved project-owner procedure.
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
 IF NOT EXISTS(SELECT FROM pg_proc WHERE oid=to_regprocedure('ielts_p064_private.request_v1(jsonb,text,jsonb)') AND md5(prosrc)='771cd7d5bb9587c48f2dab95fc29d85d' AND pg_get_userbyid(proowner)='ielts_p064_authority' AND prosecdef AND proacl::text='{ielts_p064_authority=X/ielts_p064_authority,ielts_p064_save=X/ielts_p064_authority,ielts_p064_settings=X/ielts_p064_authority,ielts_p065_executor=X/ielts_p064_authority}' AND proconfig=ARRAY['search_path=pg_catalog, pg_temp','lock_timeout=750ms'])
 OR pg_has_role('postgres','ielts_p064_authority','SET') OR pg_has_role('postgres','ielts_p064_authority','USAGE')
 OR has_schema_privilege('ielts_p064_authority','ielts_p064_private','CREATE')
 OR (SELECT count(*) FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p064_authority'::regrole)<>1
 OR NOT EXISTS(SELECT FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p064_authority'::regrole AND grantor='supabase_admin'::regrole AND admin_option AND NOT inherit_option AND NOT set_option)
 THEN RAISE EXCEPTION 'R04_SESSION_WRITER_BEFORE_IELTS_P064_PRIVATE'; END IF;
 IF NOT EXISTS(SELECT FROM pg_proc WHERE oid=to_regprocedure('ielts_p065_private.request_v1(jsonb,text,jsonb)') AND md5(prosrc)='2076cd9d08400e0563b94a55978ef718' AND pg_get_userbyid(proowner)='ielts_p065_executor' AND prosecdef AND proacl::text='{ielts_p065_executor=X/ielts_p065_executor,ielts_p064_save=X/ielts_p065_executor}' AND proconfig=ARRAY['search_path=pg_catalog, pg_temp','lock_timeout=750ms','TimeZone=UTC'])
 OR pg_has_role('postgres','ielts_p065_executor','SET') OR pg_has_role('postgres','ielts_p065_executor','USAGE')
 OR has_schema_privilege('ielts_p065_executor','ielts_p065_private','CREATE')
 OR (SELECT count(*) FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p065_executor'::regrole)<>1
 OR NOT EXISTS(SELECT FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p065_executor'::regrole AND grantor='supabase_admin'::regrole AND admin_option AND NOT inherit_option AND NOT set_option)
 THEN RAISE EXCEPTION 'R04_SESSION_WRITER_BEFORE_IELTS_P065_PRIVATE'; END IF;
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
   INTO STRICT patched,metadata FROM pg_proc WHERE oid=target AND md5(prosrc)='771cd7d5bb9587c48f2dab95fc29d85d';
 FOR part IN SELECT * FROM (VALUES
  ($old$or operation is distinct from 'snapshot'$old$,$new$or operation is null or operation not in ('snapshot','issue','check_submission')$new$)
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
 IF NOT EXISTS(SELECT FROM pg_proc WHERE oid=target AND md5(prosrc)='9060b4b1b1039f1225607c88aa6d4f2e'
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
   INTO STRICT patched,metadata FROM pg_proc WHERE oid=target AND md5(prosrc)='2076cd9d08400e0563b94a55978ef718';
 FOR part IN SELECT * FROM (VALUES
  ($old$or operation is distinct from 'snapshot'$old$,$new$or operation is null or operation not in ('snapshot','activity','present_activity','reject_activity','observe','uncertain','authorize','register','read','execute','list','receipt')$new$)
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
 IF NOT EXISTS(SELECT FROM pg_proc WHERE oid=target AND md5(prosrc)='1181b7aea53e5528c6d5a5b6a4d83980'
    AND jsonb_build_array(proowner,proacl,proconfig,prosecdef,provolatile,proparallel)=metadata)
 THEN RAISE EXCEPTION 'R04_P065_PATCH_POSTCONDITION'; END IF;
END
$patch$;
RESET ROLE;
REVOKE CREATE ON SCHEMA ielts_p065_private FROM ielts_p065_executor;
REVOKE ielts_p065_executor FROM postgres;

ALTER ROLE ielts_r04_operator LOGIN;
INSERT INTO ielts_p065_private.lab_owners (learner_id,installation_id)
 VALUES ('6855d7d4-12b0-49db-a09c-f3f6b35a2d3d','35a55b55-ab3e-4e32-a375-843ea602bdae');
DO $gate$
BEGIN
 IF current_user <> 'postgres' OR session_user <> 'postgres'
 OR (SELECT count(*) FROM learner_private.learner_profiles)<>1
 OR NOT EXISTS(SELECT FROM learner_private.learner_profiles WHERE learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' AND revision=0 AND timezone='Asia/Ho_Chi_Minh')
 OR (SELECT count(*) FROM ielts_p063_private.contexts)<>1
 OR (SELECT count(*) FROM ielts_p064_private.enrollments)<>1
 OR NOT EXISTS (SELECT FROM ielts_p063_private.contexts c JOIN ielts_p064_private.enrollments e ON (e.learner_id,e.installation_id)=(c.owner_id,c.installation_id) WHERE c.owner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' AND c.installation_id='35a55b55-ab3e-4e32-a375-843ea602bdae' AND c.session_id='c1ced769-165e-49c4-89fd-3390ef970153' AND c.ingress='ielts_r04_ingress' AND c.timezone='Asia/Ho_Chi_Minh' AND e.settings_login='ielts_r04_settings_disabled' AND e.save_login='ielts_r04_save' AND e.resource='urn:ielts:r04:hosted-pilot' AND e.client='r04-native-qualification-v1')
 OR (SELECT count(*) FROM ielts_p065_private.lab_owners)<>1
 OR NOT EXISTS(SELECT FROM ielts_p065_private.lab_owners
      WHERE learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' AND installation_id='35a55b55-ab3e-4e32-a375-843ea602bdae')
 OR EXISTS(SELECT FROM ielts_p064_private.grants)
 OR EXISTS(SELECT FROM ielts_p064_private.consent)
 OR EXISTS(SELECT FROM ielts_p065_private.manifests)
 OR EXISTS(SELECT FROM learner_private.learning_events)
 OR EXISTS(SELECT FROM learner_private.study_sessions)
 OR EXISTS(SELECT FROM ielts_p03_private.synthetic_permissions WHERE can_write)
 OR has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
 THEN RAISE EXCEPTION 'R04_SESSION_DEPLOYMENT_BASELINE'; END IF;
 IF NOT EXISTS(SELECT FROM pg_proc WHERE oid=to_regprocedure('ielts_p064_private.request_v1(jsonb,text,jsonb)') AND md5(prosrc)='9060b4b1b1039f1225607c88aa6d4f2e' AND pg_get_userbyid(proowner)='ielts_p064_authority' AND prosecdef AND proacl::text='{ielts_p064_authority=X/ielts_p064_authority,ielts_p064_save=X/ielts_p064_authority,ielts_p064_settings=X/ielts_p064_authority,ielts_p065_executor=X/ielts_p064_authority}' AND proconfig=ARRAY['search_path=pg_catalog, pg_temp','lock_timeout=750ms'])
 OR pg_has_role('postgres','ielts_p064_authority','SET') OR pg_has_role('postgres','ielts_p064_authority','USAGE')
 OR has_schema_privilege('ielts_p064_authority','ielts_p064_private','CREATE')
 OR (SELECT count(*) FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p064_authority'::regrole)<>1
 OR NOT EXISTS(SELECT FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p064_authority'::regrole AND grantor='supabase_admin'::regrole AND admin_option AND NOT inherit_option AND NOT set_option)
 THEN RAISE EXCEPTION 'R04_SESSION_WRITER_AFTER_IELTS_P064_PRIVATE'; END IF;
 IF NOT EXISTS(SELECT FROM pg_proc WHERE oid=to_regprocedure('ielts_p065_private.request_v1(jsonb,text,jsonb)') AND md5(prosrc)='1181b7aea53e5528c6d5a5b6a4d83980' AND pg_get_userbyid(proowner)='ielts_p065_executor' AND prosecdef AND proacl::text='{ielts_p065_executor=X/ielts_p065_executor,ielts_p064_save=X/ielts_p065_executor}' AND proconfig=ARRAY['search_path=pg_catalog, pg_temp','lock_timeout=750ms','TimeZone=UTC'])
 OR pg_has_role('postgres','ielts_p065_executor','SET') OR pg_has_role('postgres','ielts_p065_executor','USAGE')
 OR has_schema_privilege('ielts_p065_executor','ielts_p065_private','CREATE')
 OR (SELECT count(*) FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p065_executor'::regrole)<>1
 OR NOT EXISTS(SELECT FROM pg_auth_members WHERE member='postgres'::regrole AND roleid='ielts_p065_executor'::regrole AND grantor='supabase_admin'::regrole AND admin_option AND NOT inherit_option AND NOT set_option)
 THEN RAISE EXCEPTION 'R04_SESSION_WRITER_AFTER_IELTS_P065_PRIVATE'; END IF;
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
     AND r.rolcanlogin=true AND NOT (r.rolinherit OR r.rolsuper OR r.rolbypassrls OR r.rolcreaterole OR r.rolcreatedb OR r.rolreplication)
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
SELECT 'R04_HOSTED_WRITER_CHECKED_REVISION_0' AS result;
ROLLBACK;
