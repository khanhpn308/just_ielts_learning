-- S02 candidate; qualify on isolated database before hosted migration.
-- Reuses only the existing authenticated, owner-scoped P05 retrieval gateway.
-- STABLE: nested reads share the outer statement snapshot. No learner writes.
begin;
create function ielts_p05_api.start_learning_session_v1(request json)
returns jsonb language plpgsql stable security invoker
set search_path = pg_catalog, pg_temp
as $fn$
declare
  q jsonb := request::jsonb;
  profile jsonb;
  rev bigint;
  today date;
  section jsonb;
  sections jsonb := '{}'::jsonb;
  spec record;
  limitations jsonb := '["BOUNDED_HISTORY","ATTEMPT_HISTORY_NOT_PERMITTED","SYNTHETIC_CURRICULUM_SCOPE"]'::jsonb;
  result jsonb;
begin
  if request is null or octet_length(request::text)>4096 or json_typeof(request)<>'object'
    or q - array['learning_intent','skill','topic','resume'] <> '{}'::jsonb
    or coalesce(q->>'learning_intent','') not in ('learn','practice','review','resume')
    or coalesce(q->>'skill','') not in ('vocabulary','collocation','reading','listening','writing','speaking','mixed')
    or (q ? 'topic' and (jsonb_typeof(q->'topic')<>'string' or length(q->>'topic') not between 1 and 128))
    or (q ? 'resume' and jsonb_typeof(q->'resume')<>'boolean')
    or exists(select 1 from json_each(request) group by key having count(*)>1)
  then raise exception 'INVALID_SESSION_REQUEST' using errcode='22023'; end if;
  profile := ielts_p05_api.retrieve_v1('{"version":"selective-retrieval-v1","operation":"get_my_profile","filters":{}}'::json);
  if profile->>'status' is distinct from 'OK' or jsonb_array_length(profile->'records')<>1
  then raise exception 'SESSION_PROFILE_UNAVAILABLE'; end if;
  rev := (profile->>'revision')::bigint;
  today := (statement_timestamp() at time zone (profile->>'timezone'))::date;
  for spec in select * from (values
    ('sessions','get_my_sessions','{"status":"candidates"}'::jsonb,10),
    ('due_reviews','get_due_reviews',jsonb_build_object('as_of',today),10),
    ('studied_items','list_studied_items',jsonb_build_object('from',today-365,'to',today+1,'activity','introductions'),50),
    ('assessments','list_studied_items',jsonb_build_object('from',today-365,'to',today+1,'activity','assessments'),20),
    ('errors','get_open_errors','{}'::jsonb,20),
    ('tracks','get_learning_roadmap','{"section":"tracks"}'::jsonb,20),
    ('units','get_learning_roadmap','{"section":"units"}'::jsonb,20),
    ('topics','get_learning_roadmap','{"section":"topics"}'::jsonb,20),
    ('progress','get_progress_summary',jsonb_build_object('from',today-29,'to',today+1,'grain','day'),30)
  ) v(key,operation,filters,max_rows)
  loop
    section := ielts_p05_api.retrieve_v1(jsonb_build_object('version','selective-retrieval-v1','operation',spec.operation,'filters',spec.filters,'limit',spec.max_rows)::json);
    if section->>'status' is distinct from 'OK' or (section->>'revision')::bigint is distinct from rev
    then raise exception 'SESSION_SNAPSHOT_MISMATCH'; end if;
    sections := sections || jsonb_build_object(spec.key,section);
    if coalesce((section->>'has_more')::boolean,false) then
      limitations := limitations || jsonb_build_array('TRUNCATED_'||upper(spec.key));
    end if;
  end loop;
  -- Do not select a session from recency if multiple candidates exist.
  if jsonb_array_length(sections->'sessions'->'records')=1 and
     not coalesce((sections->'sessions'->>'has_more')::boolean,false) then
    section := ielts_p05_api.retrieve_v1(jsonb_build_object('version','selective-retrieval-v1','operation','get_session_summary','filters',jsonb_build_object('session_id',sections->'sessions'->'records'->0->>'session_id'))::json);
    if section->>'status' is distinct from 'OK' or (section->>'revision')::bigint is distinct from rev
    then raise exception 'SESSION_SNAPSHOT_MISMATCH'; end if;
    sections := sections || jsonb_build_object('checkpoint',section);
  else
    limitations := limitations || '["SESSION_SELECTION_REQUIRED_OR_NO_ACTIVE_SESSION"]'::jsonb;
  end if;
  result := jsonb_build_object('version','session-snapshot-v1','operation','start_learning_session','status','PARTIAL','revision',rev,'profile',profile,'sections',sections,'limitations',limitations,'write_performed',false,'logical_learner_reads',1);
  if octet_length(result::text)>125000 then raise exception 'SESSION_SNAPSHOT_TOO_LARGE'; end if;
  return result;
end
$fn$;
-- No broadened table permissions. Explicitly restrict execution.
revoke all on function ielts_p05_api.start_learning_session_v1(json) from public, anon, authenticated;
grant execute on function ielts_p05_api.start_learning_session_v1(json) to authenticated;
commit;
