-- P02 isolated prototype. The internal Data API exposes only this RPC schema.
create schema ielts_p02_api;
create role ielts_p02_reader nologin noinherit nobypassrls;
revoke all on schema ielts_p02_api from public, anon, authenticated, service_role;
grant usage on schema ielts_p02_api to authenticated;

revoke all on all sequences in schema learner_private from public, anon, authenticated, service_role;
grant usage on schema learner_private to ielts_p02_reader;
grant select (learner_id, timezone, target_band, revision)
  on learner_private.learner_profiles to ielts_p02_reader;
grant select (learner_id, event_id, batch_id, committed_revision, commit_sequence, payload_hash, received_at)
  on learner_private.learning_events to ielts_p02_reader;
grant execute on function learner_private.get_event_receipt(uuid) to ielts_p02_reader;
create policy p02_profile_read on learner_private.learner_profiles for select to ielts_p02_reader
  using (learner_id = (select auth.uid()));
create policy p02_receipt_read on learner_private.learning_events for select to ielts_p02_reader
  using (learner_id = (select auth.uid()));

-- The definer has column-level SELECT and remains subject to forced RLS.
-- Keep private schema grants away from the shared authenticated role.
create function ielts_p02_api.get_my_profile()
returns jsonb language sql stable security definer set search_path = pg_catalog
as $$
  select jsonb_build_object('timezone', p.timezone, 'target_band', p.target_band, 'revision', p.revision)
  from learner_private.learner_profiles p
  where p.learner_id = (select auth.uid())
$$;

create function ielts_p02_api.get_event_receipt(requested_event_id uuid)
returns jsonb language sql stable security definer set search_path = pg_catalog
as $$
  select to_jsonb(r) from learner_private.get_event_receipt(requested_event_id) r
$$;

revoke all on all functions in schema ielts_p02_api from public, anon, authenticated, service_role;
grant execute on function ielts_p02_api.get_my_profile(), ielts_p02_api.get_event_receipt(uuid)
  to authenticated;

grant usage, create on schema ielts_p02_api to ielts_p02_reader;
grant ielts_p02_reader to postgres with inherit false, set true;
alter function ielts_p02_api.get_my_profile() owner to ielts_p02_reader;
alter function ielts_p02_api.get_event_receipt(uuid) owner to ielts_p02_reader;
grant ielts_p02_reader to postgres with inherit false, set false;
revoke all on schema ielts_p02_api from ielts_p02_reader;
