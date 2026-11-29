-- The local operator provisions the installation, operation permits and REST grants separately.
create extension if not exists pgcrypto with schema extensions;
create schema ielts_p05_private;
create schema ielts_p05_api;
create role ielts_p05_reader nologin noinherit nobypassrls;
revoke all on schema ielts_p05_private, ielts_p05_api from public, anon, authenticated, service_role;
grant usage on schema learner_private, ielts_p05_private, ielts_p03_private, extensions to ielts_p05_reader;
grant execute on function ielts_p03_private.authorized_owner() to ielts_p05_reader;
grant select (issuer) on ielts_p03_private.synthetic_deployment to ielts_p05_reader;
grant select (learner_id, can_read_receipts) on ielts_p03_private.synthetic_permissions to ielts_p05_reader;
create policy p05_owner_read on ielts_p03_private.synthetic_permissions for select to ielts_p05_reader
  using (learner_id = (select auth.uid()));

create table ielts_p05_private.installation (
  singleton boolean primary key default true check (singleton),
  installation_id uuid not null,
  cursor_key bytea not null check (octet_length(cursor_key) = 32)
);
create table ielts_p05_private.read_permits (
  learner_id uuid not null references learner_private.learner_profiles,
  operation text not null check (operation in (
    'get_due_reviews','get_item_state','list_studied_items','get_recent_vocabulary',
    'get_review_history','get_frequently_forgotten_items','get_open_errors','get_recurring_errors',
    'get_error_history','get_my_sessions','get_session_summary','get_learning_roadmap',
    'get_progress_summary','get_attempt_history','get_my_profile','get_event_receipt')),
  allow_large_page boolean not null default false,
  primary key (learner_id, operation)
);
alter table ielts_p05_private.installation enable row level security;
alter table ielts_p05_private.installation force row level security;
alter table ielts_p05_private.read_permits enable row level security;
alter table ielts_p05_private.read_permits force row level security;
create policy p05_read_installation on ielts_p05_private.installation for select to ielts_p05_reader using (true);
create policy p05_read_own_permits on ielts_p05_private.read_permits for select to ielts_p05_reader
  using (learner_id = (select auth.uid()));
grant select on ielts_p05_private.installation, ielts_p05_private.read_permits to ielts_p05_reader;

-- Explicit column grants exclude evidence prose, answer fields and raw event or batch documents.
do $$
declare rel text; cols text;
begin
  for rel, cols in select * from (values
    ('learner_profiles', 'learner_id, timezone, target_band, revision, active_track'),
    ('learning_items', 'learner_id, entry_key, expression, pos, sense_key, kind, normalization_version, first_studied_date, first_session_id, import_id'),
    ('vocabulary_state', 'learner_id, entry_key, level, review_stage, last_outcome, last_review_date, next_review_date, review_count, lapse_count, last_advanced_date, policy_version, revision'),
    ('learning_events', 'learner_id, entry_key, event_id, batch_id, event_type, local_date, observed_at, timezone, utc_offset_seconds, policy_version, source_ref_id, session_id, commit_sequence, committed_revision, received_at, payload_hash'),
    ('review_history', 'learner_id, event_id, entry_key, local_date, outcome, timing, assessment_kind, previous_level, new_level, previous_stage, new_stage, previous_due, new_due, counted_review, counted_lapse'),
    ('item_sources', 'learner_id, entry_key, source_ref_id, event_id, evidence_type'),
    ('source_refs', 'learner_id, source_ref_id, ref_kind, repository, commit_sha, source_path, source_id, unit_key, item_id, question_id, user_material_id, verification'),
    ('study_sessions', 'learner_id, session_id, opened_at, closed_at, local_date, timezone, skill, activity_type, source_ref_id, track_id, unit_key, goal, status, current_item, attempted_scope, observed_outcomes, next_action, duration_seconds, revision'),
    ('practice_attempts', 'learner_id, attempt_id, event_id, session_id, source_ref_id, skill, scope, attempt_type, local_date, duration_seconds, evidence_medium, assessment_status, assessment_limits'),
    ('attempt_items', 'learner_id, attempt_id, item_id, outcome, verification'),
    ('error_groups', 'learner_id, group_id, signature_version, category, question_type, skill, status, retest_due, next_action'),
    ('error_occurrences', 'learner_id, error_id, event_id, group_id, session_id, attempt_id, attempt_item_id, local_date, import_id, suspected_cause, verified_cause, principle_ids, correction_procedure'),
    ('error_retests', 'learner_id, group_id, event_id, local_date, result'),
    ('track_state', 'learner_id, track_id, current_unit_key, unfinished_item, revision'),
    ('unit_progress', 'learner_id, track_id, unit_key, event_id, status, evidence_item_ids, last_studied_date, next_action'),
    ('topic_progress', 'learner_id, topic_id, event_id, status, last_studied_date, next_action')
  ) as grants(rel, cols)
  loop
    execute format('grant select (%s) on learner_private.%I to ielts_p05_reader', cols, rel);
    execute format('create policy p05_owner_read on learner_private.%I for select to ielts_p05_reader
      using (learner_id = (select auth.uid()))', rel);
  end loop;
end
$$;

create function ielts_p05_private.token_encode(data bytea)
returns text language sql immutable strict set search_path = pg_catalog as $$
  select translate(encode(data, 'base64'), E'+/=\n', '-_')
$$;

create function ielts_p05_private.token_decode(data text)
returns bytea language sql immutable strict set search_path = pg_catalog as $$
  select decode(translate(data, '-_', '+/') || repeat('=', (4 - length(data) % 4) % 4), 'base64')
$$;

create function ielts_p05_private.iso_date(value text)
returns date language plpgsql immutable strict set search_path = pg_catalog as $$
begin
  if value !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' or value not between '0001-01-01' and '9998-12-31' then
    raise exception 'INVALID_DATE' using errcode = 'P0501';
  end if;
  return make_date(substring(value,1,4)::int, substring(value,6,2)::int, substring(value,9,2)::int);
end
$$;

-- One STABLE call pins all reads including authorization, revision, counts and row data
-- to the calling statement's MVCC snapshot. SQL templates and key casts are server constants.
create function ielts_p05_api.retrieve_v1(request json)
returns jsonb language plpgsql stable security definer
set search_path = pg_catalog, pg_temp set timezone = 'UTC' set datestyle = 'ISO, YMD'
as $$
declare
  owner_id uuid;
  op text;
  opts jsonb;
  effective jsonb;
  request_doc jsonb;
  allowed text[];
  value jsonb;
  name text;
  session_key uuid;
  source_key uuid;
  event_key uuid;
  chosen_skill learner_private.skill;
  chosen_kind learner_private.item_kind;
  window_start date;
  window_end date;
  as_of date;
  today date;
  zone text;
  owner_revision bigint;
  max_rows integer;
  large_page boolean;
  budget integer := 65536;
  installation ielts_p05_private.installation%rowtype;
  cursor_text text;
  cursor_doc jsonb;
  cursor_body bytea;
  cursor_mac bytea;
  binding text;
  position jsonb;
  last_position jsonb;
  truncated boolean := false;
  total bigint;
  extra jsonb := '{}'::jsonb;
  envelope jsonb;
  records jsonb := '[]'::jsonb;
  output jsonb;
  candidate jsonb;
  row_data record;
  statement_sql text;
  key_type text := 'bigint';
  sort_name text;
begin
  owner_id := ielts_p03_private.authorized_owner();
  if owner_id is null then
    raise exception 'learner read denied' using errcode = '42501';
  end if;
  if request is null or octet_length(request::text) > 32768 or json_typeof(request) <> 'object' then
    raise exception 'INVALID_REQUEST' using errcode = 'P0501';
  end if;
  if exists (select from json_each(request) group by key having count(*) > 1)
     or (json_typeof(request->'filters') = 'object' and exists (
       select from json_each(case when json_typeof(request->'filters') = 'object'
         then request->'filters' else '{}'::json end) group by key having count(*) > 1)) then
    raise exception 'DUPLICATE_FIELD' using errcode = 'P0501';
  end if;
  request_doc := request::jsonb;
  op := request_doc->>'operation';
  opts := coalesce(request_doc->'filters', '{}'::jsonb);
  if request_doc->>'version' is distinct from 'selective-retrieval-v1'
     or jsonb_typeof(request_doc->'operation') is distinct from 'string'
     or (request_doc - array['version','operation','filters','limit','large_page','cursor']) <> '{}'::jsonb
     or jsonb_typeof(opts) <> 'object' then
    raise exception 'INVALID_REQUEST' using errcode = 'P0501';
  end if;

  allowed := case op
    when 'get_due_reviews' then array['as_of','overdue_only']
    when 'get_item_state' then array['entry_keys']
    when 'list_studied_items' then array['entry_keys','period','from','to','session_id','source_ref_id','kind','activity']
    when 'get_recent_vocabulary' then array['period','from','to','session_id','source_ref_id','activity']
    when 'get_review_history' then array['entry_keys','from','to','session_id','source_ref_id']
    when 'get_frequently_forgotten_items' then array['from','to']
    when 'get_open_errors' then array['skill','from','to','session_id','source_ref_id']
    when 'get_recurring_errors' then array['skill','from','to','session_id','source_ref_id']
    when 'get_error_history' then array['group_id','skill','from','to','session_id','source_ref_id']
    when 'get_my_sessions' then array['skill','status','source_ref_id','from','to']
    when 'get_session_summary' then array['session_id','skill','source_ref_id']
    when 'get_learning_roadmap' then array['section','track_id','topic_id']
    when 'get_progress_summary' then array['from','to','grain']
    when 'get_attempt_history' then array['skill','scope','from','to','session_id','source_ref_id','attempt_type','attempt_id']
    when 'get_my_profile' then array[]::text[]
    when 'get_event_receipt' then array['event_id']
  end;
  if allowed is null then raise exception 'UNSUPPORTED_OPERATION' using errcode = 'P0501'; end if;
  select * into installation from ielts_p05_private.installation;
  select p.allow_large_page into large_page from ielts_p05_private.read_permits p
    where p.learner_id = owner_id and p.operation = op;
  if installation.installation_id is null or large_page is null or
     (op = 'get_event_receipt' and not exists (
       select from ielts_p03_private.synthetic_permissions where learner_id = owner_id and can_read_receipts
     )) then
    raise exception 'learner read denied' using errcode = '42501';
  end if;

  select p.revision, p.timezone into owner_revision, zone
    from learner_private.learner_profiles p where p.learner_id = owner_id;
  if owner_revision is null then raise exception 'learner read denied' using errcode = '42501'; end if;
  today := (statement_timestamp() at time zone zone)::date;
  if opts - allowed <> '{}'::jsonb then raise exception 'UNSUPPORTED_FILTER' using errcode = 'P0501'; end if;

  for name, value in select key, j.value from jsonb_each(opts) j loop
    if (case name
      when 'overdue_only' then jsonb_typeof(value) <> 'boolean'
      when 'entry_keys' then jsonb_typeof(value) <> 'array'
      else jsonb_typeof(value) <> 'string' or length(value #>> '{}') not between 1 and 128
    end) then raise exception 'INVALID_FILTER' using errcode = 'P0501'; end if;
    if name in ('session_id','source_ref_id','event_id','group_id','attempt_id')
       and (value #>> '{}') !~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' then
      raise exception 'INVALID_IDENTIFIER' using errcode = 'P0501';
    end if;
  end loop;
  if opts ? 'entry_keys' then
    if jsonb_array_length(opts->'entry_keys') not between 1 and 20 or exists (
      select from jsonb_array_elements(opts->'entry_keys') v
      where jsonb_typeof(v) <> 'string' or (v #>> '{}')::learner_private.entry_key is null)
      or (select count(distinct v) from jsonb_array_elements(opts->'entry_keys') v)
        <> jsonb_array_length(opts->'entry_keys') then
      raise exception 'INVALID_ENTRY_KEYS' using errcode = 'P0501';
    end if;
  end if;
  if (opts ? 'period' and (opts->>'period' not in ('today','yesterday') or opts ?| array['from','to']))
     or (opts ? 'activity' and opts->>'activity' not in ('introductions','encounters','assessments','source_links'))
     or (opts ? 'status' and opts->>'status' not in ('candidates','active','paused','closed','unknown','all'))
     or (opts ? 'section' and opts->>'section' not in ('tracks','units','topics'))
     or (opts ? 'grain' and opts->>'grain' not in ('day','week','month'))
     or (opts ? 'attempt_type' and opts->>'attempt_type' not in ('unseen','repeat','transfer','strategy','unknown')) then
    raise exception 'INVALID_FILTER' using errcode = 'P0501';
  end if;

  session_key := (opts->>'session_id')::uuid;
  source_key := (opts->>'source_ref_id')::uuid;
  event_key := (opts->>'event_id')::uuid;
  chosen_skill := (opts->>'skill')::learner_private.skill;
  chosen_kind := (case when op = 'get_recent_vocabulary' then 'vocabulary' else opts->>'kind' end)::learner_private.item_kind;
  window_start := ielts_p05_private.iso_date(opts->>'from');
  window_end := ielts_p05_private.iso_date(opts->>'to');
  as_of := coalesce(ielts_p05_private.iso_date(opts->>'as_of'), today);

  if opts->>'period' in ('today','yesterday') then
    window_start := today - case opts->>'period' when 'yesterday' then 1 else 0 end;
    window_end := window_start + 1;
  elsif op in ('list_studied_items','get_recent_vocabulary') and session_key is null
      and window_start is null and window_end is null then
    window_start := today;
    window_end := today + 1;
  end if;
  if (window_start is null) <> (window_end is null)
     or window_end - window_start not between 1 and 366
     or (op in ('get_frequently_forgotten_items','get_recurring_errors','get_progress_summary') and window_start is null)
     or (op = 'get_progress_summary' and coalesce(opts->>'grain','month') = 'day'
         and window_end - window_start > 100) then
    raise exception 'INVALID_DATE_WINDOW' using errcode = 'P0501';
  end if;
  if (op = 'get_item_state' and not opts ? 'entry_keys')
     or (op = 'get_event_receipt' and event_key is null)
     or (op = 'get_session_summary' and session_key is null)
     or (op = 'get_learning_roadmap' and
       ((opts ? 'topic_id' and coalesce(opts->>'section','tracks') <> 'topics')
        or (opts ? 'track_id' and opts->>'section' = 'topics'))) then
    raise exception 'INVALID_FILTER' using errcode = 'P0501';
  end if;

  if (request_doc ? 'limit' and (jsonb_typeof(request_doc->'limit') <> 'number'
      or request_doc->>'limit' !~ '^[1-9][0-9]{0,2}$'))
     or (request_doc ? 'large_page' and jsonb_typeof(request_doc->'large_page') <> 'boolean')
     or (request_doc ? 'cursor' and jsonb_typeof(request_doc->'cursor') <> 'string') then
    raise exception 'INVALID_PAGE' using errcode = 'P0501';
  end if;
  max_rows := coalesce((request_doc->>'limit')::integer, case op when 'get_due_reviews' then 10 else 50 end);
  if max_rows > 100 or (max_rows > 50 and not (large_page and coalesce((request_doc->>'large_page')::boolean, false))) then
    raise exception 'LIMIT_EXCEEDED' using errcode = 'P0501';
  end if;
  cursor_text := request_doc->>'cursor';
  if op in ('get_my_profile','get_event_receipt','get_session_summary','get_item_state') then
    if request_doc ?| array['limit','cursor','large_page'] then raise exception 'INVALID_PAGE' using errcode = 'P0501'; end if;
    max_rows := case op when 'get_item_state' then 20 else 1 end;
    budget := case op when 'get_item_state' then 65536 when 'get_session_summary' then 32768 else 16384 end;
  end if;

  effective := opts || jsonb_strip_nulls(jsonb_build_object(
    'from', window_start, 'to', window_end,
    'as_of', case when op = 'get_due_reviews' then as_of end,
    'overdue_only', case when op = 'get_due_reviews' then coalesce(opts->'overdue_only','false'::jsonb) end,
    'activity', case when op in ('list_studied_items','get_recent_vocabulary') then coalesce(opts->>'activity','introductions') end,
    'kind', case when op = 'get_recent_vocabulary' then 'vocabulary' end,
    'status', case when op = 'get_my_sessions' then coalesce(opts->>'status','candidates') end,
    'section', case when op = 'get_learning_roadmap' then coalesce(opts->>'section','tracks') end,
    'grain', case when op = 'get_progress_summary' then coalesce(opts->>'grain','month') end,
    'current_as_of', case when op = 'get_progress_summary' then today end));

  -- Bound parameters throughout: owner, normalized filters, from, to, as_of,
  -- exact session, source, skill, kind, receipt ID, cursor keys, page size.
  case op
    when 'get_due_reviews' then
      key_type := 'date';
      sort_name := 'due_date,entry_key';
      select jsonb_build_object('due', count(*), 'overdue', count(*) filter (where v.next_review_date < as_of))
      into extra from learner_private.vocabulary_state v
      where v.learner_id = owner_id and v.next_review_date <= as_of and v.policy_version = 'learning-policy-v1';
      total := (extra->>case when (effective->>'overdue_only')::boolean then 'overdue' else 'due' end)::bigint;
      statement_sql := $query$
        select v.next_review_date k1, v.entry_key::text collate "C" k2,
          jsonb_build_object('entry_key',v.entry_key,'expression',i.expression,'pos',i.pos,'sense_key',i.sense_key,
            'normalization_version',i.normalization_version,'first_session_id',i.first_session_id,
            'level',v.level,'review_stage',v.review_stage,'last_outcome',v.last_outcome,
            'next_review_date',v.next_review_date,'last_review_date',v.last_review_date,'review_count',v.review_count,
            'lapse_count',v.lapse_count,'last_advanced_date',v.last_advanced_date,'policy_version',v.policy_version,
            'revision',v.revision) doc
        from learner_private.vocabulary_state v
        join learner_private.learning_items i using (learner_id,entry_key)
        where v.learner_id = $1 and v.next_review_date <= $5 and v.policy_version = 'learning-policy-v1'
          and (not ($2->>'overdue_only')::boolean or v.next_review_date < $5)
      $query$;
    when 'get_item_state' then
      sort_name := 'entry_key';
      statement_sql := $query$
        select 0::bigint k1, k.entry_key collate "C" k2,
          jsonb_build_object('entry_key',k.entry_key,'found',i.entry_key is not null,
            'item',case when i.entry_key is not null then jsonb_build_object(
              'expression',i.expression,'pos',i.pos,'sense_key',i.sense_key,'kind',i.kind,
              'normalization_version',i.normalization_version,'first_studied_date',i.first_studied_date,
              'first_session_id',i.first_session_id) end,
            'srs',case when v.entry_key is not null then jsonb_build_object(
              'level',v.level,'review_stage',v.review_stage,'last_outcome',v.last_outcome,
              'last_review_date',v.last_review_date,'next_review_date',v.next_review_date,'review_count',v.review_count,
              'lapse_count',v.lapse_count,'last_advanced_date',v.last_advanced_date,'policy_version',v.policy_version,
              'revision',v.revision,'supported_schedule',v.policy_version = 'learning-policy-v1' and v.next_review_date is not null)
            end) doc
        from jsonb_array_elements_text($2->'entry_keys') k(entry_key)
        left join learner_private.learning_items i on i.learner_id = $1 and i.entry_key = k.entry_key collate "C"
        left join learner_private.vocabulary_state v on v.learner_id = i.learner_id and v.entry_key = i.entry_key
      $query$;
    when 'list_studied_items', 'get_recent_vocabulary' then
      case effective->>'activity'
        when 'introductions' then
          key_type := 'date';
          sort_name := 'first_studied_date,entry_key';
          statement_sql := $query$
            select i.first_studied_date k1, i.entry_key::text collate "C" k2,
              jsonb_build_object('entry_key',i.entry_key,'expression',i.expression,'pos',i.pos,'sense_key',i.sense_key,
                'kind',i.kind,'normalization_version',i.normalization_version,'first_studied_date',i.first_studied_date,
                'session_id',i.first_session_id,'source_ref_id',e.source_ref_id,'event_id',e.event_id,
                'membership_origin',case when e.event_id is not null then 'committed_introduction' else 'unverified_legacy' end) doc
            from learner_private.learning_items i
            left join learner_private.learning_events e
              on e.learner_id = i.learner_id and e.entry_key = i.entry_key and e.event_type = 'ITEM_INTRODUCED'
            where i.learner_id = $1 and i.first_studied_date is not null
              and ($3 is null or i.first_studied_date >= $3 and i.first_studied_date < $4)
              and ($6 is null or i.first_session_id = $6) and ($7 is null or e.source_ref_id = $7)
              and (not $2 ? 'entry_keys' or $2->'entry_keys' ? i.entry_key)
              and ($9 is null or i.kind = $9)
          $query$;
        when 'source_links' then
          sort_name := 'commit_sequence';
          statement_sql := $query$
            select e.commit_sequence k1, ''::text k2, jsonb_build_object(
              'entry_key',i.entry_key,'kind',i.kind,'event_id',e.event_id,'local_date',e.local_date,
              'session_id',e.session_id,'evidence_type',l.evidence_type,'source_ref_id',s.source_ref_id,
              'source',jsonb_build_object('ref_kind',s.ref_kind,'repository',s.repository,'commit_sha',s.commit_sha,
                'source_path',s.source_path,'source_id',s.source_id,'unit_key',s.unit_key,'item_id',s.item_id,
                'question_id',s.question_id,'user_material_id',s.user_material_id,'verification',s.verification)) doc
            from learner_private.item_sources l
            join learner_private.learning_items i using (learner_id,entry_key)
            join learner_private.learning_events e using (learner_id,event_id)
            join learner_private.source_refs s on s.learner_id = l.learner_id and s.source_ref_id = l.source_ref_id
            where l.learner_id = $1 and e.entry_key = i.entry_key and e.source_ref_id = l.source_ref_id
              and ($3 is null or e.local_date >= $3 and e.local_date < $4)
              and ($6 is null or e.session_id = $6) and ($7 is null or l.source_ref_id = $7)
              and (not $2 ? 'entry_keys' or $2->'entry_keys' ? i.entry_key)
              and ($9 is null or i.kind = $9)
          $query$;
        else
          sort_name := 'commit_sequence';
          statement_sql := $query$
            select e.commit_sequence k1, ''::text k2, jsonb_build_object(
              'entry_key',i.entry_key,'expression',i.expression,'pos',i.pos,'sense_key',i.sense_key,'kind',i.kind,
              'normalization_version',i.normalization_version,'event_type',e.event_type,'event_id',e.event_id,
              'local_date',e.local_date,'session_id',e.session_id,'source_ref_id',e.source_ref_id,
              'outcome',r.outcome,'policy_version',e.policy_version) doc
            from learner_private.learning_events e join learner_private.learning_items i using (learner_id,entry_key)
            left join learner_private.review_history r using (learner_id,event_id)
            where e.learner_id = $1 and e.event_type = case $2->>'activity'
                when 'encounters' then 'ITEM_REENCOUNTERED'::learner_private.event_kind else 'ITEM_ASSESSED' end
              and (e.event_type = 'ITEM_REENCOUNTERED' or r.event_id is not null)
              and ($3 is null or e.local_date >= $3 and e.local_date < $4)
              and ($6 is null or e.session_id = $6) and ($7 is null or e.source_ref_id = $7)
              and (not $2 ? 'entry_keys' or $2->'entry_keys' ? i.entry_key)
              and ($9 is null or i.kind = $9)
          $query$;
      end case;
    when 'get_review_history' then
      sort_name := 'local_date_desc,event_id';
      statement_sql := $query$
        select (date '2000-01-01' - r.local_date)::bigint k1, r.event_id::text k2,
          jsonb_build_object('entry_key',r.entry_key,'expression',i.expression,'event_id',r.event_id,
            'session_id',e.session_id,'source_ref_id',e.source_ref_id,'local_date',r.local_date,
            'observed_at',e.observed_at,'timezone',e.timezone,'utc_offset_seconds',e.utc_offset_seconds,
            'assessment_kind',r.assessment_kind,'timing',r.timing,'outcome',r.outcome,'previous_level',r.previous_level,
            'new_level',r.new_level,'previous_stage',r.previous_stage,'new_stage',r.new_stage,'previous_due',r.previous_due,
            'new_due',r.new_due,'counted_review',r.counted_review,'counted_lapse',r.counted_lapse,
            'commit_sequence',e.commit_sequence,'policy_version',e.policy_version) doc
        from learner_private.review_history r
        join learner_private.learning_events e using (learner_id,event_id)
        join learner_private.learning_items i on i.learner_id = r.learner_id and i.entry_key = r.entry_key
        where r.learner_id = $1 and e.event_type = 'ITEM_ASSESSED'
          and ($3 is null or r.local_date >= $3 and r.local_date < $4)
          and ($6 is null or e.session_id = $6) and ($7 is null or e.source_ref_id = $7)
          and (not $2 ? 'entry_keys' or $2->'entry_keys' ? r.entry_key)
      $query$;
    when 'get_frequently_forgotten_items' then
      sort_name := 'failed_assessments_desc,entry_key';
      statement_sql := $query$
        select -f.failed k1, f.entry_key::text collate "C" k2,
          jsonb_build_object('entry_key',f.entry_key,'expression',i.expression,'pos',i.pos,'sense_key',i.sense_key,
            'failed_assessments',f.failed,'failed_days',f.days,'current_lapse_count',v.lapse_count,
            'current_level',v.level,'current_stage',v.review_stage,'current_policy_version',v.policy_version) doc
        from (select r.learner_id,r.entry_key,count(*) failed,count(distinct r.local_date) days
          from learner_private.review_history r where r.learner_id = $1 and r.outcome = 'failed'
            and r.local_date >= $3 and r.local_date < $4
          group by r.learner_id,r.entry_key) f
        join learner_private.learning_items i using (learner_id,entry_key)
        left join learner_private.vocabulary_state v using (learner_id,entry_key)
      $query$;
    when 'get_open_errors', 'get_recurring_errors' then
      sort_name := case op when 'get_open_errors' then 'retest_due_nulls_last,group_id' else 'occurrences_desc,group_id' end;
      statement_sql := $query$
        select CASE_KEY k1, g.group_id::text k2,
          jsonb_build_object('group_id',g.group_id,'skill',g.skill,'category',g.category,'question_type',g.question_type,
            'status',g.status,'signature_version',g.signature_version,'occurrences',coalesce(o.n,0),
            'first_date',o.first_date,'latest_date',o.latest_date,'retest_due',g.retest_due,'next_action',g.next_action,
            'retest',case when t.event_id is not null then jsonb_build_object(
              'event_id',t.event_id,'local_date',t.local_date,'result',t.result) end) doc
        from learner_private.error_groups g
        left join (
          select o.group_id,count(*) n,min(o.local_date) first_date,max(o.local_date) latest_date
          from learner_private.error_occurrences o join learner_private.learning_events e using (learner_id,event_id)
          where o.learner_id = $1 and o.import_id is null and e.event_type = 'ERROR_OBSERVED'
            and ($3 is null or o.local_date >= $3 and o.local_date < $4)
            and ($6 is null or o.session_id = $6) and ($7 is null or e.source_ref_id = $7)
          group by o.group_id
        ) o using (group_id)
        left join lateral (
          select t.event_id,t.local_date,t.result from learner_private.error_retests t
          where t.learner_id = g.learner_id and t.group_id = g.group_id
          order by t.local_date desc nulls last,t.event_id limit 1
        ) t on true
        where g.learner_id = $1 and ($8 is null or g.skill = $8) and CASE_FILTER
      $query$;
      if op = 'get_open_errors' then
        statement_sql := replace(replace(statement_sql,'CASE_KEY',
          'coalesce((g.retest_due - date ''2000-01-01'')::bigint,2147483648)'),'CASE_FILTER',
          'g.status in (''open'',''retest_due'',''unknown'') and (($3 is null and $6 is null and $7 is null) or o.n > 0)');
      else
        statement_sql := replace(replace(statement_sql,'CASE_KEY','-o.n'),'CASE_FILTER','o.n >= 2');
      end if;
    when 'get_error_history' then
      sort_name := 'local_date_desc_nulls_last,error_id';
      statement_sql := $query$
        select coalesce((date '2000-01-01' - o.local_date)::bigint,2147483648) k1, o.error_id::text k2,
          jsonb_build_object('error_id',o.error_id,'event_id',o.event_id,'group_id',o.group_id,'session_id',o.session_id,
            'source_ref_id',e.source_ref_id,'attempt_id',o.attempt_id,'attempt_item_id',o.attempt_item_id,'local_date',o.local_date,
            'category',g.category,'skill',g.skill,'suspected_cause',o.suspected_cause,'verified_cause',o.verified_cause,
            'principle_ids',o.principle_ids,'remedy',o.correction_procedure,'policy_version',e.policy_version) doc
        from learner_private.error_occurrences o join learner_private.error_groups g using (learner_id,group_id)
        join learner_private.learning_events e using (learner_id,event_id)
        where o.learner_id = $1 and o.import_id is null and e.event_type = 'ERROR_OBSERVED'
          and ($3 is null or o.local_date >= $3 and o.local_date < $4)
          and ($6 is null or o.session_id = $6) and ($7 is null or e.source_ref_id = $7)
          and ($8 is null or g.skill = $8) and (not $2 ? 'group_id' or o.group_id = ($2->>'group_id')::uuid)
      $query$;
    when 'get_my_sessions', 'get_session_summary' then
      sort_name := 'session_revision_desc,session_id';
      statement_sql := $query$
        select -s.revision k1, s.session_id::text k2, jsonb_build_object('session_id',s.session_id,'opened_at',s.opened_at,
          'closed_at',s.closed_at,'local_date',s.local_date,'timezone',s.timezone,'skill',s.skill,'activity_type',s.activity_type,
          'source_ref_id',s.source_ref_id,'track_id',s.track_id,'unit_key',s.unit_key,'status',s.status,
          'current_item',s.current_item,'next_action',s.next_action,'duration_seconds',s.duration_seconds,'revision',s.revision)
          || SESSION_DETAIL doc
        from learner_private.study_sessions s
        where s.learner_id = $1 and ($3 is null or s.local_date >= $3 and s.local_date < $4)
          and ($6 is null or s.session_id = $6) and ($7 is null or s.source_ref_id = $7)
          and ($8 is null or s.skill = $8) and SESSION_FILTER
      $query$;
      if op = 'get_session_summary' then
        statement_sql := replace(replace(statement_sql,'SESSION_FILTER','true'),'SESSION_DETAIL',$detail$
          jsonb_build_object('goal',s.goal,'attempted_scope',s.attempted_scope,'observed_outcomes',s.observed_outcomes,
            'source',(select jsonb_build_object('ref_kind',r.ref_kind,'repository',r.repository,'commit_sha',r.commit_sha,
              'source_path',r.source_path,'source_id',r.source_id,'unit_key',r.unit_key,'item_id',r.item_id,
              'question_id',r.question_id,'user_material_id',r.user_material_id,'verification',r.verification)
              from learner_private.source_refs r where r.learner_id = s.learner_id and r.source_ref_id = s.source_ref_id),
            'activity_counts',(select jsonb_build_object(
              'introductions',count(*) filter (where e.event_type = 'ITEM_INTRODUCED'),
              'encounters',count(*) filter (where e.event_type = 'ITEM_REENCOUNTERED'),
              'assessments',count(*) filter (where e.event_type = 'ITEM_ASSESSED'),
              'error_occurrences',count(*) filter (where e.event_type = 'ERROR_OBSERVED'),
              'practice_attempts',count(*) filter (where e.event_type = 'ATTEMPT_RECORDED'))
              from learner_private.learning_events e where e.learner_id = s.learner_id and e.session_id = s.session_id))
        $detail$);
      else
        statement_sql := replace(replace(statement_sql,'SESSION_DETAIL',$detail$'{}'::jsonb$detail$),'SESSION_FILTER',$filter$
          case $2->>'status' when 'candidates' then s.status in ('active','paused')
            or (s.status = 'closed' and s.current_item is not null)
            when 'all' then true else s.status = $2->>'status' end
        $filter$);
      end if;
    when 'get_learning_roadmap' then
      sort_name := 'curriculum_key';
      statement_sql := case effective->>'section'
        when 'tracks' then $query$
          select 0::bigint k1,t.track_id::text collate "C" k2,jsonb_build_object('track_id',t.track_id,
            'current_unit_key',t.current_unit_key,'unfinished_item',t.unfinished_item,
            'active',coalesce(p.active_track = t.track_id,false),'revision',t.revision) doc
          from learner_private.track_state t join learner_private.learner_profiles p using (learner_id)
          where t.learner_id = $1 and (not $2 ? 'track_id' or t.track_id = $2->>'track_id')
        $query$
        when 'units' then $query$
          select 0::bigint k1,jsonb_build_array(u.track_id,u.unit_key)::text k2,
            jsonb_build_object('track_id',u.track_id,'unit_key',u.unit_key,'status',u.status,'event_id',u.event_id,
              'evidence_count',cardinality(u.evidence_item_ids),'last_studied_date',u.last_studied_date,
              'next_action',u.next_action,'policy_version',e.policy_version) doc
          from learner_private.unit_progress u join learner_private.learning_events e using (learner_id,event_id)
          where u.learner_id = $1 and (not $2 ? 'track_id' or u.track_id = $2->>'track_id')
        $query$
        else $query$
          select 0::bigint k1,t.topic_id::text collate "C" k2,
            jsonb_build_object('topic_id',t.topic_id,'status',t.status,'event_id',t.event_id,
              'last_studied_date',t.last_studied_date,'next_action',t.next_action,'policy_version',e.policy_version) doc
          from learner_private.topic_progress t join learner_private.learning_events e using (learner_id,event_id)
          where t.learner_id = $1 and (not $2 ? 'topic_id' or t.topic_id = $2->>'topic_id')
        $query$ end;
    when 'get_attempt_history' then
      sort_name := 'local_date_desc_nulls_last,attempt_id';
      statement_sql := $query$
        select coalesce((date '2000-01-01' - a.local_date)::bigint,2147483648) k1, a.attempt_id::text k2,
          jsonb_build_object('attempt_id',a.attempt_id,'event_id',a.event_id,'session_id',a.session_id,
            'source_ref_id',a.source_ref_id,'skill',a.skill,'scope',a.scope,'recorded_attempt_type',a.attempt_type,
            'local_date',a.local_date,'duration_seconds',a.duration_seconds,'evidence_medium',a.evidence_medium,
            'recorded_assessment_status',a.assessment_status,'assessment_limits',a.assessment_limits,'policy_version',e.policy_version,
            'verified_accuracy',null,'acoustic_assessment',null,'classification_verified',false,
            'evidence_coverage',(select jsonb_build_object('recorded_items',count(*),
              'items_with_outcomes',count(*) filter (where ai.outcome is not null and ai.outcome <> 'unassessed'),
              'items_marked_verified',count(*) filter (where ai.verification = 'verified'))
              from learner_private.attempt_items ai where ai.learner_id = a.learner_id and ai.attempt_id = a.attempt_id)) doc
        from learner_private.practice_attempts a join learner_private.learning_events e using (learner_id,event_id)
        where a.learner_id = $1 and e.event_type = 'ATTEMPT_RECORDED'
          and ($3 is null or a.local_date >= $3 and a.local_date < $4)
          and ($6 is null or a.session_id = $6) and ($7 is null or a.source_ref_id = $7)
          and ($8 is null or a.skill = $8) and (not $2 ? 'scope' or a.scope = $2->>'scope')
          and (not $2 ? 'attempt_type' or coalesce(a.attempt_type,'unknown') = $2->>'attempt_type')
          and (not $2 ? 'attempt_id' or a.attempt_id = ($2->>'attempt_id')::uuid)
      $query$;
    when 'get_my_profile' then
      sort_name := 'singleton';
      statement_sql := $query$
        select 0::bigint k1,''::text k2,jsonb_build_object('timezone',p.timezone,'target_band',p.target_band,
          'active_track',p.active_track,'revision',p.revision) doc
        from learner_private.learner_profiles p where p.learner_id = $1
      $query$;
    when 'get_event_receipt' then
      sort_name := 'singleton';
      statement_sql := $query$
        select 0::bigint k1,''::text k2,receipt doc
        from ielts_p03_api.get_event_receipt($10) receipt where receipt is not null
      $query$;
    when 'get_progress_summary' then
      key_type := 'date';
      sort_name := 'bucket_start';
      select jsonb_build_object(
        'valid_on',today,'scheduled_items',count(*),
        'due',count(*) filter (where next_review_date <= today),
        'overdue',count(*) filter (where next_review_date < today),
        'unknown_due',count(*) filter (where next_review_date is null),
        'mastery',jsonb_build_array(count(*) filter (where level = 0), count(*) filter (where level = 1),
          count(*) filter (where level = 2), count(*) filter (where level = 3)),
        'unknown_mastery',count(*) filter (where level is null),
        'stages',jsonb_build_array(count(*) filter (where review_stage = 0), count(*) filter (where review_stage = 1),
          count(*) filter (where review_stage = 2), count(*) filter (where review_stage = 3),
          count(*) filter (where review_stage = 4), count(*) filter (where review_stage = 5)),
        'unknown_stage',count(*) filter (where review_stage is null),
        'units', (select jsonb_build_object('completed',count(*) filter (where status = 'completed'),
           'partial',count(*) filter (where status = 'partial'),'no_evidence',count(*) filter (where status = 'no_evidence'))
           from learner_private.unit_progress where learner_id = owner_id),
        'topics', (select jsonb_build_object('completed',count(*) filter (where status = 'completed'),
           'partial',count(*) filter (where status = 'partial'),'no_evidence',count(*) filter (where status = 'no_evidence'))
           from learner_private.topic_progress where learner_id = owner_id),
        'unsupported_schedule_rows',(select count(*) from learner_private.vocabulary_state
          where learner_id = owner_id and policy_version <> 'learning-policy-v1'))
      into extra from learner_private.vocabulary_state
      where learner_id = owner_id and policy_version = 'learning-policy-v1';
      extra := jsonb_build_object('current_state',extra,'retention',null,'verified_practice_accuracy',null,
        'limitations',jsonb_build_array('RETENTION_DEFINITION_PENDING','VERIFIED_GRADING_UNAVAILABLE','SYNTHETIC_CURRICULUM_SCOPE'));
      statement_sql := $query$
        select series.bucket::date k1, ''::text k2,
          jsonb_build_object('bucket_start',series.bucket::date,'from',greatest(series.bucket::date,$3),
            'to',least((series.bucket + step.span)::date,$4))
          || ielts_p05_private.bucket($1,greatest(series.bucket::date,$3),least((series.bucket + step.span)::date,$4)) doc
        from (select ('1 ' || ($2->>'grain'))::interval span) step
        cross join lateral generate_series(date_trunc($2->>'grain',$3::timestamp),
          ($4 - 1)::timestamp,step.span) series(bucket)
      $query$;
  end case;

  if op = 'get_frequently_forgotten_items' then
    select count(distinct r.entry_key), jsonb_build_object('failed_assessments',count(*),
        'unique_failed_items',count(distinct r.entry_key))
    into total, extra from learner_private.review_history r
    where r.learner_id = owner_id and r.outcome = 'failed' and r.local_date >= window_start and r.local_date < window_end;
  end if;

  if op in ('get_open_errors','get_recurring_errors','get_error_history') and window_start is not null then
    select jsonb_build_object('excluded_unknown_date_occurrences',count(*)) into extra
    from learner_private.error_occurrences o join learner_private.error_groups g using (learner_id,group_id)
    join learner_private.learning_events e using (learner_id,event_id)
    where o.learner_id = owner_id and o.local_date is null and o.import_id is null and e.event_type = 'ERROR_OBSERVED'
      and (session_key is null or o.session_id = session_key) and (source_key is null or e.source_ref_id = source_key)
      and (chosen_skill is null or g.skill = chosen_skill)
      and (not effective ? 'group_id' or g.group_id = (effective->>'group_id')::uuid)
      and (op <> 'get_open_errors' or g.status in ('open','retest_due','unknown'));
  end if;

  binding := encode(sha256(convert_to(jsonb_build_array('p05-cursor-v1',
    installation.installation_id,owner_id,op,effective,zone,sort_name,max_rows)::text,'UTF8')), 'hex');
  if cursor_text is not null then
    if length(cursor_text) > 2724 or cursor_text !~ '^[A-Za-z0-9_-]+[.][A-Za-z0-9_-]{43}$' then
      raise exception 'INVALID_CURSOR' using errcode = 'P0501';
    end if;
    cursor_body := ielts_p05_private.token_decode(split_part(cursor_text,'.',1));
    cursor_mac := ielts_p05_private.token_decode(split_part(cursor_text,'.',2));
    if cursor_text <> ielts_p05_private.token_encode(cursor_body) || '.' || ielts_p05_private.token_encode(cursor_mac)
       or extensions.hmac(cursor_mac,installation.cursor_key,'sha256') <>
         extensions.hmac(extensions.hmac(cursor_body,installation.cursor_key,'sha256'),installation.cursor_key,'sha256') then
      raise exception 'INVALID_CURSOR' using errcode = 'P0501';
    end if;
    cursor_doc := convert_from(cursor_body,'UTF8')::jsonb;
    if cursor_doc->>'v' is distinct from 'p05-cursor-v1' or cursor_doc->>'binding' is distinct from binding then
      raise exception 'INVALID_CURSOR' using errcode = 'P0501';
    end if;
    if (cursor_doc->>'revision')::bigint is distinct from owner_revision then
      return jsonb_build_object('version','selective-retrieval-v1','status','REJECTED','code','STALE_CURSOR',
        'refresh_required',true,'revision',owner_revision);
    end if;
    position := cursor_doc->'position';
  end if;

  if total is null then
    execute 'select count(*) from (' || statement_sql || ') q'
    into total using owner_id,effective,window_start,window_end,as_of,session_key,source_key,chosen_skill,chosen_kind,event_key;
  end if;

  envelope := jsonb_build_object('version','selective-retrieval-v1','status','OK','operation',op,'revision',owner_revision,
    'filters',effective,'timezone',zone,'sort',sort_name,'total_matching',total,'limit',max_rows,
    'byte_budget',budget,'meta',extra);

  for row_data in execute 'select q.k1::text k1,q.k2,doc from (' || statement_sql || ') q'
    || case when position is not null then format(' where (k1,k2 collate "C") > ($11::%s,$12::text collate "C")', key_type)
      else '' end
    || ' order by q.k1,q.k2 collate "C" limit $13'
  using owner_id,effective,window_start,window_end,as_of,session_key,source_key,chosen_skill,chosen_kind,event_key,
    position->>0,convert_from(ielts_p05_private.token_decode(position->>1),'UTF8'),max_rows + 1
  loop
    candidate := records || jsonb_build_array(row_data.doc);
    if jsonb_array_length(records) = max_rows
       or octet_length((envelope || jsonb_build_object('records',candidate))::text) > budget - 3000 then
      truncated := true;
      exit;
    end if;
    records := candidate;
    last_position := jsonb_build_array(row_data.k1,ielts_p05_private.token_encode(convert_to(row_data.k2,'UTF8')));
  end loop;

  cursor_text := null;
  if truncated then
    if last_position is null or op in ('get_my_profile','get_event_receipt','get_session_summary','get_item_state') then
      raise exception 'BYTE_BUDGET_EXCEEDED' using errcode = 'P0501';
    end if;
    cursor_body := convert_to(jsonb_build_object('v','p05-cursor-v1','binding',binding,'revision',owner_revision,
      'position',last_position)::text,'UTF8');
    cursor_text := ielts_p05_private.token_encode(cursor_body) || '.'
      || ielts_p05_private.token_encode(extensions.hmac(cursor_body,installation.cursor_key,'sha256'));
  end if;
  output := envelope || jsonb_build_object('records',records,'returned_count',jsonb_array_length(records),
    'has_more',truncated,'next_cursor',cursor_text);
  if octet_length(output::text) > budget then
    raise exception 'BYTE_BUDGET_EXCEEDED' using errcode = 'P0501';
  end if;
  return output;
exception
  when sqlstate 'P0501' then
    return jsonb_build_object('version','selective-retrieval-v1','status','REJECTED','code',sqlerrm);
  when data_exception or check_violation then
    return jsonb_build_object('version','selective-retrieval-v1','status','REJECTED','code',
      case when cursor_text is not null then 'INVALID_CURSOR' else 'INVALID_REQUEST_DATA' end);
  when insufficient_privilege then
    raise exception 'learner read denied' using errcode = '42501';
  when others then
    return jsonb_build_object('version','selective-retrieval-v1','status','REJECTED','code','RETRIEVAL_FAILED');
end
$$;

create function ielts_p05_private.bucket(owner_id uuid, from_day date, to_day date)
returns jsonb language sql stable set search_path = pg_catalog, pg_temp as $$
  select jsonb_build_object(
    'introduced_items',(select count(*) from learner_private.learning_items
      where learner_id = $1 and import_id is null and first_studied_date >= $2 and first_studied_date < $3),
    'encounter_events',e.encounters,'reencountered_items',e.reencountered,
    'assessment_events',r.n,'assessed_items',r.items,'daily_counted_reviews',r.counted_reviews,
    'failed_assessments',r.failures,'lapses',r.lapses,
    'error_occurrences',o.n,'distinct_error_groups',o.groups,
    'sessions_opened',s.n,'sessions_closed',e.closed,'study_seconds_known',s.seconds,
    'sessions_with_known_duration',s.known,
    'practice_attempts',a.n,'practice_qualitative',a.qualitative,'practice_unverified',a.unverified,
    'practice_unassessed',a.unassessed,'practice_recorded_verified',a.recorded_verified)
  from lateral (
    select count(*) filter (where event_type = 'ITEM_REENCOUNTERED') encounters,
      count(distinct entry_key) filter (where event_type = 'ITEM_REENCOUNTERED') reencountered,
      count(*) filter (where event_type = 'SESSION_CLOSED') closed
    from learner_private.learning_events
    where learner_id = $1 and local_date >= $2 and local_date < $3
      and event_type in ('ITEM_REENCOUNTERED','SESSION_CLOSED')
  ) e cross join lateral (
    select count(*) n,count(distinct entry_key) items,count(*) filter (where counted_review) counted_reviews,
      count(*) filter (where outcome = 'failed') failures,count(*) filter (where counted_lapse) lapses
    from learner_private.review_history where learner_id = $1 and local_date >= $2 and local_date < $3
  ) r cross join lateral (
    select count(*) n,count(distinct o.group_id) groups
    from learner_private.error_occurrences o join learner_private.learning_events e using (learner_id,event_id)
    where o.learner_id = $1 and o.import_id is null and e.event_type = 'ERROR_OBSERVED'
      and o.local_date >= $2 and o.local_date < $3
  ) o cross join lateral (
    select count(*) n,count(duration_seconds) known,sum(duration_seconds) seconds
    from learner_private.study_sessions where learner_id = $1 and local_date >= $2 and local_date < $3
  ) s cross join lateral (
    select count(*) n,count(*) filter (where a.assessment_status = 'qualitative') qualitative,
      count(*) filter (where a.assessment_status = 'unverified') unverified,
      count(*) filter (where a.assessment_status = 'unassessed') unassessed,
      count(*) filter (where a.assessment_status = 'verified') recorded_verified
    from learner_private.practice_attempts a join learner_private.learning_events e using (learner_id,event_id)
    where a.learner_id = $1 and e.event_type = 'ATTEMPT_RECORDED' and a.local_date >= $2 and a.local_date < $3
  ) a
$$;

revoke execute on all functions in schema ielts_p05_api, ielts_p05_private
  from public, anon, authenticated, service_role;
grant execute on function ielts_p05_private.token_encode(bytea),ielts_p05_private.token_decode(text),
  ielts_p05_private.iso_date(text),ielts_p05_private.bucket(uuid,date,date) to ielts_p05_reader;
grant usage on schema ielts_p03_api to ielts_p05_reader;
grant ielts_p03_writer to postgres with inherit false, set true;
set local role ielts_p03_writer;
grant execute on function ielts_p03_api.get_event_receipt(uuid) to ielts_p05_reader;
reset role;
grant ielts_p03_writer to postgres with inherit false, set false;

grant create, usage on schema ielts_p05_api to ielts_p05_reader;
grant ielts_p05_reader to postgres with inherit false, set true;
alter function ielts_p05_api.retrieve_v1(json) owner to ielts_p05_reader;
grant ielts_p05_reader to postgres with inherit false, set false;
revoke create on schema ielts_p05_api from ielts_p05_reader;
