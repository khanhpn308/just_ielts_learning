BEGIN;
-- R04.7C.5 exact pilot deployment candidate; requires an already authorized DDL principal.
-- No role grants, SET ROLE, owner changes, enrollment, or application write activation.
-- Execute as a single transaction through the authorized migration workflow.
DO $gate$
BEGIN
 IF EXISTS (
   SELECT FROM learner_private.learning_events
 ) OR EXISTS (
   SELECT FROM learner_private.study_sessions
 ) OR EXISTS (
   SELECT FROM ielts_p063_private.contexts
 ) OR EXISTS (
   SELECT FROM ielts_p064_private.enrollments
 ) OR EXISTS (
   SELECT FROM ielts_p065_private.lab_owners
 ) OR EXISTS (
   SELECT FROM learner_private.source_refs
 ) OR (SELECT count(*) FROM learner_private.learner_profiles)<>1
 OR NOT EXISTS (SELECT FROM learner_private.learner_profiles
   WHERE learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' AND revision=0 AND timezone='Asia/Ho_Chi_Minh')
 OR EXISTS (SELECT FROM learner_private.policy_versions WHERE policy_version IN ('p03-synthetic-v1','session-lifecycle-v1'))
 OR has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
 THEN RAISE EXCEPTION 'R04_DEPLOYMENT_BASELINE_MISMATCH'; END IF;
 IF EXISTS (
 SELECT FROM (VALUES
 ('ielts_p03_private.project_v1(learner_private.learning_events)','2f6e4d30e7f1b51dee36ee6007eb719a','postgres',false),
 ('ielts_p03_private.resolve_reducer(text,smallint)','5cae8e2e93ec4002a4d0b9091e06dd21','postgres',false),
 ('ielts_p03_private.project_versioned(learner_private.learning_events,jsonb,boolean)','a27da28d4c212be3bd1a957a281b7a5a','postgres',false),
 ('ielts_p064_private.request_v1(jsonb,text,jsonb)','f4c1ca5993b1a123193195f7588a4590','ielts_p064_authority',true)
 ) AS e(signature,body_md5,owner_name,is_definer)
 LEFT JOIN pg_proc p ON p.oid=to_regprocedure(e.signature)
 WHERE p.oid IS NULL OR md5(p.prosrc) IS DISTINCT FROM e.body_md5
 OR pg_get_userbyid(p.proowner) IS DISTINCT FROM e.owner_name
 OR p.prosecdef IS DISTINCT FROM e.is_definer
 ) THEN RAISE EXCEPTION 'R04_DEPLOYMENT_FUNCTION_DRIFT'; END IF;
 IF EXISTS (
 SELECT FROM pg_proc p
 WHERE p.oid IN (
 to_regprocedure('ielts_p03_private.project_v1(learner_private.learning_events)'),
 to_regprocedure('ielts_p03_private.resolve_reducer(text,smallint)'),
 to_regprocedure('ielts_p03_private.project_versioned(learner_private.learning_events,jsonb,boolean)'),
 to_regprocedure('ielts_p064_private.request_v1(jsonb,text,jsonb)'))
 AND NOT pg_has_role(current_user,p.proowner,'USAGE')
 ) THEN RAISE EXCEPTION 'R04_DEPLOYMENT_DDL_OWNER_REQUIRED'; END IF;
END
$gate$;
DO $patch$
DECLARE
  target regprocedure;
  original text;
  before_text text;
  after_text text;
  expected integer;
  original_meta jsonb;
  final_meta jsonb;
  change record;
BEGIN
  FOR change IN SELECT * FROM (VALUES
    ($sig$ielts_p03_private.project_v1(learner_private.learning_events)$sig$, $old$if e.policy_version <> 'p03-synthetic-v1' or e.contract_version <> 1 then$old$, $new$if e.contract_version <> 1 or (e.policy_version <> 'p03-synthetic-v1' and not (
    e.policy_version = 'session-lifecycle-v1' and e.event_type in ('SESSION_OPENED','SESSION_PAUSED','SESSION_CLOSED')
    and e.source_ref_id is null and not (p ? 'track_id' or p ? 'unit_key')
  )) then$new$, 1),
    ($sig$ielts_p03_private.resolve_reducer(text,smallint)$sig$, $old$('p03-synthetic-v1', 'p03-project-v1', 'draft')$old$, $new$('p03-synthetic-v1', 'p03-project-v1', 'draft')
       or ((policy_version, reducer_version, policy_status) =
         ('session-lifecycle-v1','session-lifecycle-project-v1','approved')
         and intervals_days = array[1,2,3,7,16,30]::smallint[])$new$, 1),
    ($sig$ielts_p03_private.project_versioned(learner_private.learning_events,jsonb,boolean)$sig$, $old$    when 'p04-srs-v1' then$old$, $new$    when 'session-lifecycle-project-v1' then
      if e.event_type not in ('SESSION_OPENED','SESSION_PAUSED','SESSION_CLOSED')
         or (write_ledger and current_user <> 'ielts_p065_executor') then
        raise exception 'POLICY_BLOCKED' using errcode = 'P0301';
      end if;
      if write_ledger then
        perform ielts_p03_private.append_event(e);
      end if;
      perform ielts_p03_private.project_v1(e);
    when 'p04-srs-v1' then$new$, 1),
    ($sig$ielts_p064_private.request_v1(jsonb,text,jsonb)$sig$, $old$event->>'policy_version' = 'p03-synthetic-v1'$old$, $new$(event->>'policy_version' = 'session-lifecycle-v1' or
          (event->>'policy_version' = 'p03-synthetic-v1' and scope->>'resource' <> 'urn:ielts:r04:hosted-pilot'))$new$, 3)
  ) AS specs(signature, old_body, new_body, occurrence_count)
  LOOP
    target := to_regprocedure(change.signature);
    IF target IS NULL THEN RAISE EXCEPTION 'R04_LIFECYCLE_FUNCTION_MISSING'; END IF;
    SELECT jsonb_build_array(proowner,proacl,proconfig,prosecdef,provolatile,proparallel)
      INTO original_meta FROM pg_proc WHERE oid=target;
    original := pg_get_functiondef(target);
    before_text := change.old_body;
    after_text := change.new_body;
    expected := change.occurrence_count;
    IF (length(original)-length(replace(original,before_text,''))) <> expected*length(before_text)
      OR strpos(original,after_text)>0 THEN RAISE EXCEPTION 'R04_LIFECYCLE_ANCHOR_MISMATCH'; END IF;
    EXECUTE replace(original,before_text,after_text);
    SELECT jsonb_build_array(proowner,proacl,proconfig,prosecdef,provolatile,proparallel)
      INTO final_meta FROM pg_proc WHERE oid=target;
    IF final_meta IS DISTINCT FROM original_meta THEN
      RAISE EXCEPTION 'R04_LIFECYCLE_METADATA_CHANGED';
    END IF;
  END LOOP;
END
$patch$;

-- Six registry intervals are required by schema; not consumed by lifecycle.
INSERT INTO learner_private.policy_versions
 (policy_version,contract_version,reducer_version,intervals_days,policy_status)
VALUES ('session-lifecycle-v1',1,'session-lifecycle-project-v1',array[1,2,3,7,16,30]::smallint[],'approved');
DO $verify$
BEGIN
 IF EXISTS (
 SELECT FROM (VALUES
 ('ielts_p03_private.project_v1(learner_private.learning_events)','96f7049918c97b0ffc2af5836470423c'),
 ('ielts_p03_private.resolve_reducer(text,smallint)','2288ad0e5b9ab4dd72088e07a228d273'),
 ('ielts_p03_private.project_versioned(learner_private.learning_events,jsonb,boolean)','22e5f11f9c583d8ec652a89cae1a3676'),
 ('ielts_p064_private.request_v1(jsonb,text,jsonb)','21b485951b70d23f9afaf28337cdf033')
 ) AS e(signature,body_md5)
 LEFT JOIN pg_proc p ON p.oid=to_regprocedure(e.signature)
 WHERE md5(p.prosrc) IS DISTINCT FROM e.body_md5
 ) OR ielts_p03_private.resolve_reducer('session-lifecycle-v1',1::smallint) IS DISTINCT FROM 'session-lifecycle-project-v1'
 OR has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
 OR EXISTS (SELECT FROM learner_private.learning_events)
 OR EXISTS (SELECT FROM ielts_p064_private.enrollments)
 THEN RAISE EXCEPTION 'R04_DEPLOYMENT_POSTCONDITION'; END IF;
END
$verify$;
COMMIT;
