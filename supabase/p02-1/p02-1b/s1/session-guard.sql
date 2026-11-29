-- Apply as supabase_admin in the isolated P02 pilot only. Keep the P02 RPCs and RLS.
grant select (id, user_id, oauth_client_id, not_after) on auth.sessions to ielts_p02_reader;
create policy p021bs1_native_session on auth.sessions for select to ielts_p02_reader
  using (user_id = (select auth.uid()));

create schema ielts_s1;
revoke all on schema ielts_s1 from public, anon, authenticated, service_role;
grant usage on schema ielts_s1 to anon, authenticated;
grant usage, create on schema ielts_s1 to ielts_p02_reader;
set local role ielts_p02_reader;

create function ielts_s1.require_native_session()
returns void language plpgsql stable security definer set search_path = pg_catalog
as $$
declare
  claims jsonb := current_setting('request.jwt.claims', true)::jsonb;
begin
  if not exists (
    select 1 from auth.sessions s
    where claims->>'iss' = 'http://127.0.0.1:55421'
      and claims->>'aud' = 'authenticated' and claims->>'role' = 'authenticated'
      and claims->'is_anonymous' = 'false'::jsonb and not (claims ? 'client_id')
      and s.id::text = claims->>'session_id' and s.user_id = auth.uid()
      and s.oauth_client_id is null and (s.not_after is null or s.not_after > now())
  ) then
    raise exception 'active native learner session required' using errcode = '42501';
  end if;
end
$$;
revoke all on function ielts_s1.require_native_session() from public;
grant execute on function ielts_s1.require_native_session() to anon, authenticated;
reset role;
revoke create on schema ielts_s1 from ielts_p02_reader;

alter role authenticator set pgrst.db_pre_request = 'ielts_s1.require_native_session';
notify pgrst, 'reload config';
