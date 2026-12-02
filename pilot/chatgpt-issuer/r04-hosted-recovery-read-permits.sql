-- Candidate read-only P05 expansion. Do not grant write or large-page privileges.
-- Intended for the existing isolated synthetic installation only. Transactional and idempotent.
DO $gate$
DECLARE
  v_owner uuid;
  old_ops constant text[] := ARRAY['get_my_profile','get_progress_summary','get_session_summary','get_item_state','get_event_receipt'];
  new_ops constant text[] := ARRAY['get_my_sessions','get_due_reviews','get_recent_vocabulary','get_open_errors','list_studied_items','get_learning_roadmap'];
BEGIN
  SELECT id INTO STRICT v_owner FROM auth.users
    WHERE email='pilot-learner@example.com' AND email_confirmed_at IS NOT NULL AND NOT is_anonymous;
  IF (SELECT count(*) FROM auth.users)<>1
    OR (SELECT count(*) FROM learner_private.learner_profiles)<>1
    OR NOT EXISTS(SELECT FROM learner_private.learner_profiles WHERE learner_id=v_owner AND revision>=3)
    OR EXISTS(SELECT FROM ielts_p05_private.read_permits WHERE learner_id<>v_owner OR allow_large_page
       OR NOT(operation=ANY(old_ops || new_ops)))
    OR (SELECT count(*) FROM ielts_p05_private.read_permits WHERE learner_id=v_owner AND operation=ANY(old_ops))<>5
    OR EXISTS(SELECT FROM ielts_p03_private.synthetic_permissions WHERE can_write)
    OR NOT has_function_privilege('authenticated','ielts_p05_api.retrieve_v1(json)','EXECUTE')
    OR has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
  THEN RAISE EXCEPTION 'R04_RECOVERY_READ_BASELINE_MISMATCH'; END IF;
  INSERT INTO ielts_p05_private.read_permits(learner_id,operation,allow_large_page)
    SELECT v_owner,op,false FROM unnest(new_ops) op
    ON CONFLICT (learner_id,operation) DO NOTHING;
  IF (SELECT count(*) FROM ielts_p05_private.read_permits WHERE learner_id=v_owner AND NOT allow_large_page)<>11
    OR has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
  THEN RAISE EXCEPTION 'R04_RECOVERY_READ_POSTCONDITION'; END IF;
END
$gate$;
