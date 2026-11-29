-- P01 draft. Leave the Data API and client grants disabled.
create role ielts_learner_worker nologin noinherit nobypassrls;
revoke all on schema learner_private from public, anon, authenticated, service_role;
revoke all on all tables in schema learner_private from public, anon, authenticated, service_role;
revoke execute on all functions in schema learner_private from public, anon, authenticated, service_role;
alter default privileges in schema learner_private revoke all on tables from public, anon, authenticated, service_role;
-- PostgreSQL grants PUBLIC EXECUTE globally by default. Revoke on each new private
-- function in its creation migration. A schema-specific default REVOKE cannot override it.
grant usage on schema learner_private, auth to ielts_learner_worker;
grant execute on function auth.uid() to ielts_learner_worker;
grant execute on function learner_private.escape_key_part(text),
  learner_private.valid_payload_v1(learner_private.event_kind, jsonb) to ielts_learner_worker;
grant select on all tables in schema learner_private to ielts_learner_worker;
revoke select on learner_private.import_batches from ielts_learner_worker;
grant insert on learner_private.source_refs, learner_private.submission_batches,
  learner_private.learning_events to ielts_learner_worker;
grant update (revision, active_track, save_consent, consent_version)
  on learner_private.learner_profiles to ielts_learner_worker;
grant insert, update on learner_private.study_sessions, learner_private.learning_items,
  learner_private.item_sources, learner_private.vocabulary_state, learner_private.review_history,
  learner_private.practice_attempts, learner_private.attempt_items, learner_private.error_groups,
  learner_private.error_occurrences, learner_private.error_retests, learner_private.track_state,
  learner_private.unit_progress, learner_private.topic_progress to ielts_learner_worker;

do $$
declare
  table_name text;
begin
  for table_name in select tablename from pg_catalog.pg_tables
    where schemaname = 'learner_private' and tablename <> 'policy_versions'
  loop
    execute format('alter table learner_private.%I enable row level security', table_name);
    execute format('alter table learner_private.%I force row level security', table_name);
    execute format(
      'create policy worker_owner on learner_private.%I for all to ielts_learner_worker
       using (learner_id = (select auth.uid())) with check (learner_id = (select auth.uid()))',
       table_name);
  end loop;
end
$$;

-- Internal contract example. A later API wrapper must verify the Supabase identity.
create function learner_private.get_event_receipt(requested_event_id uuid)
returns table (event_id uuid, batch_id uuid, committed_revision bigint, commit_sequence bigint,
               payload_hash text, received_at timestamptz)
language sql stable security invoker set search_path = pg_catalog
as $$
  select e.event_id, e.batch_id, e.committed_revision, e.commit_sequence,
         encode(e.payload_hash, 'hex'), e.received_at
  from learner_private.learning_events e
  where e.learner_id = (select auth.uid()) and e.event_id = requested_event_id
$$;
revoke all on function learner_private.get_event_receipt(uuid) from public, anon, authenticated, service_role;
grant execute on function learner_private.get_event_receipt(uuid) to ielts_learner_worker;
