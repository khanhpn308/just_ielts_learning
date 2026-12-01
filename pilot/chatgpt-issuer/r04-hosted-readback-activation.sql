-- Isolated synthetic pilot only: authorize three owner-only P05 reads.
-- No enrollment, runtime privilege changes, direct P03 RPC grant or write permission.
BEGIN;
DO $gate$
DECLARE v_owner constant uuid := '6855d7d4-12b0-49db-a09c-f3f6b35a2d3d';
BEGIN
  IF current_user <> 'postgres' OR session_user <> 'postgres'
  OR (SELECT count(*) FROM auth.users)<>1
  OR NOT EXISTS(SELECT FROM auth.users WHERE id=v_owner AND email='pilot-learner@example.com'
      AND email_confirmed_at IS NOT NULL AND NOT is_anonymous)
  OR (SELECT count(*) FROM learner_private.learner_profiles)<>1
  OR NOT EXISTS(SELECT FROM learner_private.learner_profiles WHERE learner_id=v_owner AND revision=0)
  OR EXISTS(SELECT FROM learner_private.learning_events)
  OR EXISTS(SELECT FROM learner_private.study_sessions)
  OR EXISTS(SELECT FROM ielts_p063_private.contexts)
  OR EXISTS(SELECT FROM ielts_p064_private.enrollments)
  OR EXISTS(SELECT FROM ielts_p065_private.lab_owners)
  OR EXISTS(SELECT FROM ielts_p03_private.synthetic_permissions)
  OR EXISTS(SELECT FROM ielts_p03_private.synthetic_save_intents)
  OR (SELECT count(*) FROM ielts_p05_private.read_permits)<>2
  OR (SELECT count(*) FROM ielts_p05_private.read_permits WHERE learner_id=v_owner
      AND operation IN ('get_my_profile','get_progress_summary') AND NOT allow_large_page)<>2
  OR NOT has_function_privilege('authenticated','ielts_p05_api.retrieve_v1(json)','EXECUTE')
  OR has_function_privilege('authenticated','ielts_p03_api.get_event_receipt(uuid)','EXECUTE')
  OR has_function_privilege('authenticated','ielts_p03_api.get_my_sessions(uuid)','EXECUTE')
  OR has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
  OR ielts_p03_private.resolve_reducer('session-lifecycle-v1',1::smallint) IS DISTINCT FROM 'session-lifecycle-project-v1'
  THEN RAISE EXCEPTION 'R04_READBACK_BASELINE_MISMATCH'; END IF;

  INSERT INTO ielts_p05_private.read_permits(learner_id,operation,allow_large_page)
    SELECT v_owner,op,false FROM unnest(ARRAY['get_session_summary','get_item_state','get_event_receipt']) op;
  -- P05 and the delegated P03 receipt getter both require this separate flag.
  INSERT INTO ielts_p03_private.synthetic_permissions(learner_id,can_write,can_read_receipts)
    VALUES (v_owner,false,true);

  IF (SELECT count(*) FROM ielts_p05_private.read_permits)<>5
  OR (SELECT count(*) FROM ielts_p05_private.read_permits WHERE learner_id=v_owner
      AND operation IN ('get_my_profile','get_progress_summary','get_session_summary','get_item_state','get_event_receipt')
      AND NOT allow_large_page)<>5
  OR (SELECT count(*) FROM ielts_p03_private.synthetic_permissions)<>1
  OR NOT EXISTS(SELECT FROM ielts_p03_private.synthetic_permissions WHERE learner_id=v_owner AND NOT can_write AND can_read_receipts)
  OR EXISTS(SELECT FROM ielts_p03_private.synthetic_save_intents)
  OR EXISTS(SELECT FROM ielts_p065_private.lab_owners)
  OR has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
  THEN RAISE EXCEPTION 'R04_READBACK_POSTCONDITION'; END IF;
END
$gate$;
COMMIT;
SELECT 'R04_SYNTHETIC_READBACK_PERMITS_READY' AS result;
