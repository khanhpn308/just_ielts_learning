-- S03 candidate: one explicitly requested, bounded, revision-consistent personal read.
-- Apply only in the disposable P05 lab until qualified. No new table grants or learner writes.
begin;
create function ielts_p05_api.get_learning_context_v1(request json)
returns jsonb language plpgsql stable security invoker
set search_path = pg_catalog, pg_temp
as $fn$
declare
  q jsonb := request::jsonb;
  intent text;
  opts jsonb;
  allowed text[];
  profile jsonb;
  rev bigint;
  zone text;
  today date;
  specs jsonb := '[]'::jsonb;
  spec jsonb;
  section jsonb;
  sections jsonb := '{}'::jsonb;
  limitations jsonb := '["BOUNDED_FIRST_PAGE","SYNTHETIC_CURRICULUM_SCOPE"]'::jsonb;
  unavailable jsonb := '[]'::jsonb;
  calls integer := 0;
  response jsonb;
  partial boolean := false;
begin
  if request is null or octet_length(request::text)>4096 or json_typeof(request)<>'object' then
    raise exception 'INVALID_CONTEXT_REQUEST' using errcode='22023';
  end if;
  opts := coalesce(q->'scope','{}'::jsonb);
  intent := q->>'intent';
  if q - array['intent','scope'] <> '{}'::jsonb
     or jsonb_typeof(q->'intent') is distinct from 'string'
     or jsonb_typeof(opts) <> 'object'
     or exists(select 1 from json_each(request) group by key having count(*)>1)
  then raise exception 'INVALID_CONTEXT_REQUEST' using errcode='22023'; end if;
  if json_typeof(request->'scope')='object' and exists(
     select 1 from json_each(request->'scope') group by key having count(*)>1)
  then raise exception 'DUPLICATE_CONTEXT_SCOPE' using errcode='22023'; end if;

  allowed := case intent
    when 'profile' then array[]::text[]
    when 'progress' then array['from','to','grain']
    when 'review_due' then array['as_of','overdue_only','include_errors']
    when 'errors' then array['skill','session_id','from','to']
    when 'history' then array['skill','from','to','status']
    when 'vocabulary_history' then array['kind','period','session_id','from','to','activity']
    when 'assessment_history' then array['skill','session_id','from','to']
    when 'resume' then array['session_id','skill']
  end;
  if allowed is null or opts - allowed <> '{}'::jsonb
     or (opts ? 'include_errors' and jsonb_typeof(opts->'include_errors') <> 'boolean')
  then raise exception 'UNSUPPORTED_CONTEXT_SCOPE' using errcode='22023'; end if;

  -- P05 remains the sole authority for live session, owner and read-permit checks.
  -- Profile is internal metadata, not returned unless requested.
  profile := ielts_p05_api.retrieve_v1('{"version":"selective-retrieval-v1","operation":"get_my_profile","filters":{}}'::json);
  calls := calls + 1;
  if profile->>'status' is distinct from 'OK' or jsonb_array_length(profile->'records')<>1
  then raise exception 'CONTEXT_PROFILE_UNAVAILABLE'; end if;
  rev := (profile->>'revision')::bigint;
  zone := profile->>'timezone';
  today := (statement_timestamp() at time zone zone)::date;

  case intent
    when 'profile' then sections := jsonb_build_object('profile',profile);
    when 'progress' then
      specs := jsonb_build_array(jsonb_build_object('key','progress','op','get_progress_summary',
        'filters',jsonb_build_object('from',today-29,'to',today+1,'grain','day')||opts,'limit',30));
    when 'review_due' then
      specs := jsonb_build_array(jsonb_build_object('key','due_reviews','op','get_due_reviews',
        'filters',opts-'include_errors','limit',10));
      if coalesce((opts->>'include_errors')::boolean,false) then
        specs := specs||jsonb_build_array(jsonb_build_object('key','errors','op','get_open_errors','filters','{}'::jsonb,'limit',10));
      end if;
    when 'errors' then
      specs := jsonb_build_array(jsonb_build_object('key','errors','op','get_open_errors','filters',opts,'limit',20));
    when 'history' then
      specs := jsonb_build_array(jsonb_build_object('key','sessions','op','get_my_sessions',
        'filters','{"status":"all"}'::jsonb||opts,'limit',20));
    when 'vocabulary_history' then
      if not (opts ?| array['period','session_id','from','to']) then
        opts := jsonb_build_object('from',today-29,'to',today+1)||opts;
        limitations := limitations||'["DEFAULT_30_DAY_WINDOW"]'::jsonb;
      end if;
      specs := jsonb_build_array(jsonb_build_object('key','lexical_history','op','list_studied_items','filters',opts,'limit',30));
    when 'assessment_history' then
      specs := jsonb_build_array(jsonb_build_object('key','assessments','op','get_attempt_history','filters',opts,'limit',20));
    when 'resume' then
      if opts ? 'session_id' then
        specs := jsonb_build_array(jsonb_build_object('key','checkpoint','op','get_session_summary','filters',opts));
      else
        specs := jsonb_build_array(jsonb_build_object('key','sessions','op','get_my_sessions',
          'filters','{"status":"candidates"}'::jsonb||opts,'limit',10));
      end if;
  end case;

  for spec in select value from jsonb_array_elements(specs) loop
    calls := calls+1;
    begin
      section := ielts_p05_api.retrieve_v1(jsonb_strip_nulls(jsonb_build_object(
        'version','selective-retrieval-v1','operation',spec->>'op','filters',spec->'filters','limit',spec->'limit'))::json);
    exception when insufficient_privilege then
      unavailable := unavailable||jsonb_build_array(spec->>'key');
      continue;
    end;
    if section->>'status' is distinct from 'OK' or (section->>'revision')::bigint is distinct from rev
    then raise exception 'CONTEXT_SNAPSHOT_MISMATCH'; end if;
    sections := sections||jsonb_build_object(spec->>'key',section);
    if coalesce((section->>'has_more')::boolean,false) then
      limitations := limitations||jsonb_build_array('TRUNCATED_'||upper(spec->>'key'));
      partial := true;
    end if;
  end loop;

  if intent='resume' and sections ? 'sessions' then
    if jsonb_array_length(sections->'sessions'->'records')=1
       and not coalesce((sections->'sessions'->>'has_more')::boolean,false) then
      calls := calls+1;
      begin
        section := ielts_p05_api.retrieve_v1(jsonb_build_object('version','selective-retrieval-v1',
          'operation','get_session_summary','filters',jsonb_build_object(
          'session_id',sections->'sessions'->'records'->0->>'session_id'))::json);
        if section->>'status' is distinct from 'OK' or (section->>'revision')::bigint is distinct from rev
        then raise exception 'CONTEXT_SNAPSHOT_MISMATCH'; end if;
        sections := sections||jsonb_build_object('checkpoint',section);
      exception when insufficient_privilege then
        unavailable := unavailable||'["checkpoint"]'::jsonb;
      end;
    elsif jsonb_array_length(sections->'sessions'->'records')>1
          or coalesce((sections->'sessions'->>'has_more')::boolean,false) then
      limitations := limitations||'["SESSION_SELECTION_REQUIRED"]'::jsonb;
      partial := true;
    else
      limitations := limitations||'["NO_SAVED_SESSION"]'::jsonb;
    end if;
  end if;
  if unavailable <> '[]'::jsonb then partial := true; end if;
  response := jsonb_build_object('version','learning-context-v1','operation','get_learning_context',
    'source','supabase_p05','intent',intent,'revision',rev,'timezone',zone,
    'status',case when sections='{}'::jsonb then 'UNAVAILABLE' when partial then 'PARTIAL' else 'OK' end,
    'sections',sections,'unavailable_sections',unavailable,'limitations',limitations,
    'write_performed',false,'logical_learner_reads',1,'internal_p05_calls',calls);
  if octet_length(response::text)>125000 then raise exception 'CONTEXT_OUTPUT_LIMIT'; end if;
  return response;
end
$fn$;
revoke all on function ielts_p05_api.get_learning_context_v1(json) from public, anon, authenticated, service_role;
grant execute on function ielts_p05_api.get_learning_context_v1(json) to authenticated;
commit;
