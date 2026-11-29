-- Synthetic overlay. Apply after P01/P02 and GoTrue have initialized.
create schema ielts_p021b;
revoke all on schema ielts_p021b from public, anon, authenticated, service_role;
grant usage on schema ielts_p021b to supabase_auth_admin, ielts_p02_reader;

create table ielts_p021b.deployment (
  singleton boolean primary key default true check (singleton),
  issuer text not null,
  resource text not null
);
insert into ielts_p021b.deployment (issuer, resource) values (:'issuer', :'resource');

create table ielts_p021b.client_grants (
  client_id uuid not null,
  learner_id uuid not null,
  resource text not null,
  can_read boolean not null,
  primary key (client_id, learner_id)
);
revoke all on all tables in schema ielts_p021b from public, anon, authenticated, service_role;
grant select on ielts_p021b.client_grants to supabase_auth_admin, ielts_p02_reader;
grant select on ielts_p021b.deployment to ielts_p02_reader;

-- Auth signs these application claims from operator configuration. The stock
-- hook input does not include the resource from the authorization request.
create function ielts_p021b.access_token_hook(event jsonb)
returns jsonb language plpgsql stable security invoker set search_path = pg_catalog
as $$
declare
  claims jsonb := (event->'claims') - 'ielts_mcp_resource' - 'ielts_mcp_permission';
  approved record;
begin
  select resource, can_read into approved
  from ielts_p021b.client_grants
  where client_id::text = claims->>'client_id' and learner_id::text = event->>'user_id';
  if found then
    claims := claims || jsonb_build_object('ielts_mcp_resource', approved.resource);
    if approved.can_read then
      claims := claims || jsonb_build_object('ielts_mcp_permission', 'learner-state:read');
    end if;
  end if;
  return jsonb_set(event, '{claims}', claims);
end
$$;
revoke all on function ielts_p021b.access_token_hook(jsonb) from public, anon, authenticated, service_role;
grant execute on function ielts_p021b.access_token_hook(jsonb) to supabase_auth_admin;

-- Put the original read implementation behind the same authorization check
-- used by MCP. Direct Data API callers face the identical database boundary.
grant create on schema ielts_p021b to ielts_p02_reader;
grant usage, create on schema ielts_p02_api to ielts_p02_reader;
grant ielts_p02_reader to postgres with inherit false, set true;
set local role ielts_p02_reader;
alter function ielts_p02_api.get_my_profile() set schema ielts_p021b;
alter function ielts_p02_api.get_event_receipt(uuid) set schema ielts_p021b;
revoke execute on function ielts_p021b.get_my_profile(), ielts_p021b.get_event_receipt(uuid) from authenticated;
reset role;
revoke create on schema ielts_p021b from ielts_p02_reader;

create function ielts_p02_api.require_learner_read()
returns boolean language plpgsql stable security definer set search_path = pg_catalog
as $$
declare
  claims jsonb := current_setting('request.jwt.claims', true)::jsonb;
begin
  if not exists (
    select 1
    from ielts_p021b.deployment d
    join ielts_p021b.client_grants g on g.resource = d.resource
    join auth.sessions s on s.user_id = g.learner_id and s.oauth_client_id = g.client_id
    where claims->>'iss' = d.issuer and claims->>'aud' = 'authenticated'
      and claims->>'role' = 'authenticated' and claims->'is_anonymous' = 'false'::jsonb
      and claims->>'ielts_mcp_resource' = d.resource
      and claims->>'ielts_mcp_permission' = 'learner-state:read' and g.can_read
      and g.client_id::text = claims->>'client_id' and g.learner_id = auth.uid()
      and s.id::text = claims->>'session_id' and (s.not_after is null or s.not_after > now())
  ) then
    raise exception 'learner read permission denied' using errcode = '42501';
  end if;
  return true;
end
$$;

create function ielts_p02_api.get_my_profile()
returns jsonb language plpgsql stable security definer set search_path = pg_catalog
as $$
begin
  perform ielts_p02_api.require_learner_read();
  return ielts_p021b.get_my_profile();
end
$$;

create function ielts_p02_api.get_event_receipt(requested_event_id uuid)
returns jsonb language plpgsql stable security definer set search_path = pg_catalog
as $$
begin
  perform ielts_p02_api.require_learner_read();
  return ielts_p021b.get_event_receipt(requested_event_id);
end
$$;

revoke all on all functions in schema ielts_p02_api from public, anon, authenticated, service_role;
grant execute on function ielts_p02_api.require_learner_read(),
  ielts_p02_api.get_my_profile(), ielts_p02_api.get_event_receipt(uuid) to authenticated;
alter function ielts_p02_api.require_learner_read() owner to ielts_p02_reader;
alter function ielts_p02_api.get_my_profile() owner to ielts_p02_reader;
alter function ielts_p02_api.get_event_receipt(uuid) owner to ielts_p02_reader;
grant ielts_p02_reader to postgres with inherit false, set false;
revoke create on schema ielts_p02_api from ielts_p02_reader;
