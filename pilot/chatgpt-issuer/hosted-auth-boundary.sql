-- Hosted pilot only, after R03 P01-P05 inert baseline. Not a canonical migration.
-- No managed Auth DDL, no learner data reads in elevated function, no RPC activation.
do $$
begin
  if current_user <> 'postgres' or not exists (select from pg_roles where rolname='ielts_p05_reader' and not rolcanlogin and not rolbypassrls)
    or not exists (select from pg_roles where rolname='ielts_p03_writer' and not rolcanlogin and not rolbypassrls)
    or exists (select from ielts_p03_private.synthetic_deployment)
    or exists (select from ielts_p05_private.installation)
    or exists (select from ielts_p05_private.read_permits)
    or has_function_privilege('authenticated','ielts_p05_api.retrieve_v1(json)','EXECUTE')
    or has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
  then raise exception 'R03 requires inert hosted pilot'; end if;
end $$;

-- The only privileged operation is validating the request's own Auth session.
-- No arguments, dynamic SQL, arbitrary-user lookups, token minting or learner table access.
-- Trusted request.jwt.claims must originate from PostgREST's authenticated JWT verification.
create function ielts_p03_private.r03_live_password_owner()
returns uuid language sql stable security definer set search_path = ''
as $$
  select s.user_id
  from auth.sessions s
  cross join ielts_p03_private.synthetic_deployment d
  cross join lateral (select nullif(current_setting('request.jwt.claims', true),'')::jsonb as j) c
  where s.user_id = (select auth.uid()) and s.id::text = c.j->>'session_id'
    and s.oauth_client_id is null and not c.j ? 'client_id'
    and (s.not_after is null or s.not_after > statement_timestamp())
    and c.j->>'iss' = d.issuer and c.j->>'aud' = 'authenticated' and c.j->>'role' = 'authenticated'
    and c.j->'is_anonymous' = 'false'::jsonb
    and case when jsonb_typeof(c.j->'exp') = 'number'
      then (c.j->>'exp')::numeric > extract(epoch from statement_timestamp()) else false end
$$;
revoke all on function ielts_p03_private.r03_live_password_owner() from public, anon, authenticated, service_role;
grant execute on function ielts_p03_private.r03_live_password_owner() to ielts_p05_reader, ielts_p03_writer;

-- Existing authorization entry stays invoker. The P03 writer needs the predicate
-- for the existing read-only receipt path; no writer RPC privilege is granted.
create or replace function ielts_p03_private.authorized_owner()
returns uuid language sql stable security invoker set search_path = pg_catalog, pg_temp
as $$ select ielts_p03_private.r03_live_password_owner() $$;

do $$
begin
  if has_schema_privilege('authenticated','ielts_p03_private','USAGE')
    or has_function_privilege('authenticated','ielts_p03_private.r03_live_password_owner()','EXECUTE')
    or has_function_privilege('anon','ielts_p03_private.r03_live_password_owner()','EXECUTE')
    or has_function_privilege('service_role','ielts_p03_private.r03_live_password_owner()','EXECUTE')
    or has_function_privilege('authenticated','ielts_p05_api.retrieve_v1(json)','EXECUTE')
    or has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
  then raise exception 'unexpected client privileges'; end if;
end $$;
