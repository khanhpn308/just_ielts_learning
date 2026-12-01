-- R04.7C.8 persistent synthetic enrollment; no P065 activation or consent.
-- Exact isolated pilot only. Execute once; repeated invocation fails closed.
BEGIN;
DO $enroll$
DECLARE
  v_owner constant uuid := '6855d7d4-12b0-49db-a09c-f3f6b35a2d3d';
  v_installation constant uuid := '35a55b55-ab3e-4e32-a375-843ea602bdae';
  v_session constant uuid := 'c1ced769-165e-49c4-89fd-3390ef970153';
BEGIN
  IF current_user <> 'postgres' OR session_user <> 'postgres'
  OR (SELECT count(*) FROM auth.users)<>1
  OR NOT EXISTS (SELECT FROM auth.users u WHERE u.id=v_owner AND u.email='pilot-learner@example.com'
       AND u.email_confirmed_at IS NOT NULL AND NOT u.is_anonymous)
  OR (SELECT count(*) FROM learner_private.learner_profiles)<>1
  OR NOT EXISTS (SELECT FROM learner_private.learner_profiles p WHERE p.learner_id=v_owner
       AND p.revision=0 AND p.timezone='Asia/Ho_Chi_Minh')
  OR EXISTS (SELECT FROM learner_private.learning_events)
  OR EXISTS (SELECT FROM learner_private.study_sessions)
  OR EXISTS (SELECT FROM learner_private.source_refs)
  OR EXISTS (SELECT FROM ielts_p063_private.contexts)
  OR EXISTS (SELECT FROM ielts_p063_private.attestations)
  OR EXISTS (SELECT FROM ielts_p064_private.enrollments)
  OR EXISTS (SELECT FROM ielts_p064_private.consent)
  OR EXISTS (SELECT FROM ielts_p064_private.grants)
  OR EXISTS (SELECT FROM ielts_p065_private.lab_owners)
  OR EXISTS (SELECT FROM ielts_p065_private.manifests)
  OR (SELECT count(*) FROM ielts_p03_private.synthetic_permissions)<>1
  OR NOT EXISTS (SELECT FROM ielts_p03_private.synthetic_permissions WHERE learner_id=v_owner AND NOT can_write AND can_read_receipts)
  OR EXISTS (SELECT FROM ielts_p03_private.synthetic_save_intents)
  OR EXISTS (SELECT FROM pg_roles WHERE rolname IN ('ielts_r04_settings','ielts_r04_settings_disabled'))
  OR (SELECT count(*) FROM pg_roles WHERE rolname IN ('ielts_r04_ingress','ielts_r04_save')
        AND rolcanlogin AND NOT (rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb OR rolreplication))<>2
  OR (SELECT count(*) FROM ielts_p05_private.read_permits)<>5
  OR (SELECT count(*) FROM ielts_p05_private.read_permits p WHERE p.learner_id=v_owner
       AND p.operation IN ('get_my_profile','get_progress_summary','get_session_summary','get_item_state','get_event_receipt') AND NOT p.allow_large_page)<>5
  OR NOT has_function_privilege('authenticated','ielts_p05_api.retrieve_v1(json)','EXECUTE')
  OR has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
  OR ielts_p03_private.resolve_reducer('session-lifecycle-v1',1::smallint)
       IS DISTINCT FROM 'session-lifecycle-project-v1'
  OR ielts_p03_private.resolve_reducer('learning-policy-v1',1::smallint)
       IS DISTINCT FROM 'p04-srs-v1'
  OR NOT EXISTS (SELECT FROM pg_proc WHERE oid=to_regprocedure('ielts_p064_private.request_v1(jsonb,text,jsonb)')
       AND md5(prosrc)='21b485951b70d23f9afaf28337cdf033')
  OR NOT EXISTS (SELECT FROM pg_proc WHERE oid=to_regprocedure('ielts_p063_private.context_v1(uuid,uuid,uuid,uuid,bigint)') AND md5(prosrc)='e92cccc629fdcd85334c342044737a04')
  OR NOT EXISTS (SELECT FROM pg_proc WHERE oid=to_regprocedure('ielts_r04_private.live_password_session(uuid,uuid,uuid)') AND md5(prosrc)='16ccfcdd14fbfbb78b6fdd5756003425')
  OR NOT EXISTS (SELECT FROM pg_proc WHERE oid=to_regprocedure('ielts_p065_private.request_v1(jsonb,text,jsonb)') AND md5(prosrc)='9d5e2c4f26056e2a5b3e5ad0d30ad83b')
  THEN RAISE EXCEPTION 'R04_PERSISTENT_ENROLLMENT_BASELINE'; END IF;

  INSERT INTO ielts_p063_private.contexts(ingress,installation_id,owner_id,session_id,timezone)
    VALUES ('ielts_r04_ingress',v_installation,v_owner,v_session,'Asia/Ho_Chi_Minh');
  INSERT INTO ielts_p064_private.enrollments(learner_id,installation_id,resource,client,save_login,settings_login)
    VALUES (v_owner,v_installation,'urn:ielts:r04:hosted-pilot','r04-native-qualification-v1',
      'ielts_r04_save','ielts_r04_settings_disabled');
  INSERT INTO learner_private.source_refs(learner_id,source_ref_id,ref_kind,repository,commit_sha,
      source_path,source_id,unit_key,item_id,verification)
    VALUES (v_owner,'17921e8a-3fca-4d97-aad8-08d23edae6d9','corpus','khanhpn308/just_ielts_learning',
      '6d94fba4447b42eda8d2b9a782525a875258db16','knowledge/vocabulary/topics/education_and_learning.json',
      'VOC-AUTH-EDU-001','EVU-ADV-U001','VOC-AUTH-EDU-001','verified');

  IF (SELECT count(*) FROM ielts_p063_private.contexts c
       WHERE c.owner_id=v_owner AND c.installation_id=v_installation AND c.session_id=v_session)<>1
  OR (SELECT count(*) FROM ielts_p064_private.enrollments e
       WHERE e.learner_id=v_owner AND e.installation_id=v_installation
         AND e.save_login='ielts_r04_save' AND e.settings_login='ielts_r04_settings_disabled')<>1
  OR (SELECT count(*) FROM learner_private.source_refs)<>1
  OR (SELECT count(*) FROM ielts_p05_private.read_permits)<>5
  OR EXISTS (SELECT FROM ielts_p065_private.lab_owners)
  OR EXISTS (SELECT FROM ielts_p064_private.consent)
  OR EXISTS (SELECT FROM ielts_p064_private.grants)
  OR EXISTS (SELECT FROM learner_private.learning_events)
  OR EXISTS (SELECT FROM learner_private.study_sessions)
  OR has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
  THEN RAISE EXCEPTION 'R04_PERSISTENT_ENROLLMENT_POSTCONDITION'; END IF;
END
$enroll$;
COMMIT;
SELECT 'R04_PERSISTENT_ENROLLMENT_READY' AS result;
