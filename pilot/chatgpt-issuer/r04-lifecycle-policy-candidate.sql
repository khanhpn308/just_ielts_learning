-- R04.7C.3 review candidate, NOT an applied Cloud migration.
-- Run in disposable CI only until an authorized deployment review.
-- No permission or role changes, enrollment or existing event rewrite.
BEGIN;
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
COMMIT;
