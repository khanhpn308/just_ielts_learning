-- Add only to the disposable P05 lab. Discovery and health use the same live-session predicate as retrieve_v1.
do $$
begin
  if not exists (select from ielts_p03_private.synthetic_deployment
                 where issuer = 'http://p03-synthetic.invalid/auth')
     or not exists (select from ielts_p05_private.installation) then
    raise exception 'enabled local lab required';
  end if;
end
$$;

create function ielts_p05_api.p06_live_session()
returns boolean language sql stable security definer set search_path = pg_catalog, pg_temp as $$
  select ielts_p03_private.authorized_owner() is not null
    and exists (select from ielts_p05_private.installation)
$$;
revoke all on function ielts_p05_api.p06_live_session() from public;
grant usage, create on schema ielts_p05_api to ielts_p05_reader;
grant ielts_p05_reader to postgres with inherit false, set true;
alter function ielts_p05_api.p06_live_session() owner to ielts_p05_reader;
set local role ielts_p05_reader;
grant execute on function ielts_p05_api.p06_live_session() to authenticated;
reset role;
grant ielts_p05_reader to postgres with inherit false, set false;
revoke all on schema ielts_p05_api from ielts_p05_reader;
