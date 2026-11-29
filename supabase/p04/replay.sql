\set ON_ERROR_STOP on
-- Apply only to the stopped lab's disposable clone. A mismatch rolls back the rebuild.
begin isolation level repeatable read;
set local timezone = 'UTC';
set local datestyle = 'ISO, YMD';
set local search_path = pg_catalog;
do $$
begin
  if current_database() <> 'p04_recovery'
     or not exists (select from ielts_p03_private.synthetic_deployment
       where issuer = 'http://p03-synthetic.invalid/auth') then
    raise exception 'replay requires the isolated P04 recovery database';
  end if;
end
$$;

create temp table replay_manifest (relation text primary key, projection_count bigint, sha256 text);
create function pg_temp.manifest()
returns table (relation text, projection_count bigint, sha256 text)
language plpgsql as $$
begin
  foreach relation in array array['learner_profiles','track_state','study_sessions','learning_items',
     'item_sources','practice_attempts','attempt_items','error_groups','error_occurrences','unit_progress',
     'topic_progress','source_refs','learning_events','submission_batches','vocabulary_state','review_history']
  loop
    return query execute format(
      'select $1, count(*), encode(sha256(convert_to(coalesce(string_agg(j::text, E''\n'' order by j::text collate "C"), ''''), ''UTF8'')), ''hex'')
       from (select to_jsonb(t) as j from learner_private.%I t) rows', relation)
      using relation;
  end loop;
end
$$;
insert into replay_manifest select * from pg_temp.manifest();

do $$
begin
  if exists (select from learner_private.import_batches)
     or exists (select from learner_private.error_retests)
     or exists (select from learner_private.vocabulary_state v
       where v.policy_version <> 'learning-policy-v1' or v.next_review_date is null
         or v.level is null or v.review_stage is null or v.last_outcome is null
         or v.review_count is null or v.lapse_count is null)
     or exists (select from learner_private.learning_events l
       where l.policy_version not in ('p03-synthetic-v1','learning-policy-v1') or l.consent_basis <> 'explicit') then
    raise exception 'unsupported history or projection in P04 replay';
  end if;
  if exists (
    select from learner_private.learner_profiles p
    left join learner_private.learning_events l using (learner_id)
    group by p.learner_id, p.revision
    having count(l.event_id) <> p.revision or (p.revision > 0 and
      (min(l.commit_sequence) <> 1 or max(l.commit_sequence) <> p.revision
       or count(distinct l.commit_sequence) <> p.revision))
  ) then
    raise exception 'revision or sequence mismatch';
  end if;
  if exists (
    select from learner_private.submission_batches b
    left join learner_private.learning_events l using (learner_id,batch_id)
    group by b.learner_id,b.batch_id,b.event_count,b.p03_request_events
    having b.p03_request_events is null or count(l.event_id) <> b.event_count
      or min(l.batch_position) <> 1 or max(l.batch_position) <> b.event_count
      or count(distinct l.batch_position) <> b.event_count
      or count(distinct l.policy_version) <> 1
      or min(l.commit_sequence - l.batch_position) <> max(l.commit_sequence - l.batch_position)
  ) then
    raise exception 'incomplete or unordered committed batch';
  end if;
end
$$;

set constraints all deferred;
update learner_private.learner_profiles set active_track = null, revision = 0;
delete from learner_private.error_occurrences;
delete from learner_private.error_groups;
delete from learner_private.attempt_items;
delete from learner_private.practice_attempts;
delete from learner_private.review_history;
delete from learner_private.vocabulary_state;
delete from learner_private.item_sources;
delete from learner_private.learning_items;
delete from learner_private.unit_progress;
delete from learner_private.topic_progress;
delete from learner_private.study_sessions;
delete from learner_private.track_state;

do $$
declare
  e learner_private.learning_events;
  b learner_private.submission_batches;
  expected learner_private.learning_events;
begin
  for e in select * from learner_private.learning_events order by learner_id, commit_sequence
  loop
    select * into strict b from learner_private.submission_batches
      where learner_id = e.learner_id and batch_id = e.batch_id;
    expected := ielts_p03_private.make_event(e.learner_id, e.batch_id, e.batch_position,
      b.p03_request_events->(e.batch_position - 1), b.received_at, e.consent_version);
    if to_jsonb(e) is distinct from to_jsonb(expected) then
      raise exception 'committed event differs from canonical request';
    end if;
    perform ielts_p03_private.project_versioned(e, b.p03_request_events->(e.batch_position - 1), false);
  end loop;
  update learner_private.learner_profiles p set revision = coalesce((
    select max(l.commit_sequence) from learner_private.learning_events l where l.learner_id = p.learner_id
  ), 0);
end
$$;
set constraints all immediate;
do $$
begin
  if exists (select * from pg_temp.manifest() except select * from replay_manifest)
     or exists (select * from replay_manifest except select * from pg_temp.manifest()) then
    raise exception 'projection counts or hashes differ';
  end if;
end
$$;

select relation, projection_count, sha256 from replay_manifest order by relation;
commit;
