-- Hosted pilot only. No enrollment, login provisioning, or write activation.
-- This overlay is deliberately not a canonical migration. The original local lab
-- continues to use the original auth-owner grants and functions.
-- R04 operator-only read-only catalog gate, after inert P06 baseline.
-- Never use this script as a write authorization or enrollment.
do $$
begin
 if (select count(*) from learner_private.learner_profiles) <> 1
 or exists(select from learner_private.learner_profiles where learner_id<>'6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' or revision<>0)
 or exists(select from learner_private.learning_events)
 or exists(select from ielts_p063_private.contexts)
 or exists(select from ielts_p064_private.enrollments)
 or exists(select from ielts_p065_private.lab_owners)
 or (select count(*) from ielts_p05_private.read_permits)<>2
 or not has_function_privilege('authenticated','ielts_p05_api.retrieve_v1(json)','EXECUTE')
 or has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
 or (select count(*) from pg_class c join pg_namespace n on n.oid=c.relnamespace where n.nspname in ('ielts_p063_private','ielts_p064_private','ielts_p065_private') and c.relkind='r' and c.relrowsecurity and c.relforcerowsecurity)<>15
 or exists(select from pg_class c join pg_namespace n on n.oid=c.relnamespace where n.nspname in ('ielts_p063_private','ielts_p064_private','ielts_p065_private') and c.relkind='r' and (not c.relrowsecurity or not c.relforcerowsecurity))
 or exists(select from pg_namespace n cross join (values ('anon'),('authenticated'),('service_role')) a(role_name) where n.nspname in ('ielts_p063_private','ielts_p064_private','ielts_p065_private') and has_schema_privilege(a.role_name,n.oid,'USAGE'))
 or exists(select from pg_proc p join pg_namespace n on n.oid=p.pronamespace cross join (values ('anon'),('authenticated'),('service_role')) a(role_name) where n.nspname in ('ielts_p063_private','ielts_p064_private','ielts_p065_private') and has_function_privilege(a.role_name,p.oid,'EXECUTE'))
 or (select count(*) from pg_roles where rolname in ('ielts_p063_authority','ielts_p063_ingress','ielts_p064_authority','ielts_p064_save','ielts_p064_settings','ielts_p065_executor') and not rolcanlogin and not rolbypassrls and not rolsuper)<>6
 then raise exception 'R04_INERT_GATE_FAILED'; end if;
end $$;
select 'PASS_R04_INERT_GATE' as result;

do $$
begin
 if current_user <> 'postgres' or session_user <> 'postgres'
 or exists(select from pg_roles where rolname in ('ielts_r04_ingress','ielts_r04_save','ielts_r04_settings'))
 or exists(select from pg_namespace where nspname='ielts_r04_private')
 or not exists(select from pg_proc where oid='ielts_p063_private.context_v1(uuid,uuid,uuid,uuid,bigint)'::regprocedure and md5(prosrc)='615b47c7b7db5ba58aa647edc0609061' and pg_get_userbyid(proowner)='ielts_p063_authority' and prosecdef)
 or not exists(select from pg_proc where oid='ielts_p064_private.request_v1(jsonb,text,jsonb)'::regprocedure and md5(prosrc)='4a5fe21b12cdbcb5837e0461c1dcb5b3' and pg_get_userbyid(proowner)='ielts_p064_authority' and prosecdef)
 or not exists(select from pg_proc where oid='ielts_p065_private.request_v1(jsonb,text,jsonb)'::regprocedure and md5(prosrc)='19cadf3234b28066ccbb422fb62eb93c' and pg_get_userbyid(proowner)='ielts_p065_executor' and prosecdef)
 or (select count(*) from pg_auth_members where member='postgres'::regrole and roleid='ielts_p063_authority'::regrole)<>1
 or not exists(select from pg_auth_members where member='postgres'::regrole and roleid='ielts_p063_authority'::regrole and grantor='supabase_admin'::regrole and admin_option and not inherit_option and not set_option)
 or (select count(*) from pg_auth_members where member='postgres'::regrole and roleid='ielts_p064_authority'::regrole)<>1
 or not exists(select from pg_auth_members where member='postgres'::regrole and roleid='ielts_p064_authority'::regrole and grantor='supabase_admin'::regrole and admin_option and not inherit_option and not set_option)
 or (select count(*) from pg_auth_members where member='postgres'::regrole and roleid='ielts_p065_executor'::regrole)<>1
 or not exists(select from pg_auth_members where member='postgres'::regrole and roleid='ielts_p065_executor'::regrole and grantor='supabase_admin'::regrole and admin_option and not inherit_option and not set_option)
 then raise exception 'R04_AUTH_OVERLAY_PRECONDITION'; end if;
end $$;
create schema ielts_r04_private;
revoke all on schema ielts_r04_private from public, anon, authenticated, service_role;
grant usage on schema ielts_r04_private to ielts_p063_authority, ielts_p064_authority, ielts_p065_executor;

-- Only a narrow boolean lookup of a password Auth session. Physical DB login,
-- exact owner and installation are checked against existing private enrollment.
-- Callers retain their canonical context/resource/client/expiry and RLS checks.
-- No generic SQL, token issuance, learner-content reads or direct client grants.
create function ielts_r04_private.live_password_session(installation uuid, owner_id uuid, auth_session uuid)
returns boolean language sql volatile security definer set search_path = ''
as $$
 select coalesce(
   owner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d'::uuid
   and case session_user
     when 'ielts_r04_ingress' then exists (
       select from ielts_p063_private.contexts c
       where c.owner_id=live_password_session.owner_id
         and c.installation_id=installation and c.ingress=session_user)
     when 'ielts_r04_save' then exists (
       select from ielts_p064_private.enrollments e
       where e.learner_id=owner_id and e.installation_id=installation and e.save_login=session_user)
     when 'ielts_r04_settings' then exists (
       select from ielts_p064_private.enrollments e
       where e.learner_id=owner_id and e.installation_id=installation and e.settings_login=session_user)
     else false end
   and exists (select from auth.sessions s where s.id=auth_session and s.user_id=owner_id
        and s.oauth_client_id is null and (s.not_after is null or s.not_after>clock_timestamp())),
   false);
$$;
revoke all on function ielts_r04_private.live_password_session(uuid,uuid,uuid) from public, anon, authenticated, service_role;
grant execute on function ielts_r04_private.live_password_session(uuid,uuid,uuid) to ielts_p063_authority, ielts_p064_authority, ielts_p065_executor;

-- Preserve function owner, ACL, config, and every other line of canonical body.
grant ielts_p063_authority to postgres with inherit false, set true;
grant create on schema ielts_p063_private to ielts_p063_authority;
set local role ielts_p063_authority;
do $r04_patch$
declare original text := pg_get_functiondef('ielts_p063_private.context_v1(uuid,uuid,uuid,uuid,bigint)'::regprocedure);
  old text := $r04_old$exists (select from auth.sessions s
    where (s.id, s.user_id) = (auth_session, context_v1.owner_id)
      and s.oauth_client_id is null and (s.not_after is null or s.not_after > statement_timestamp()))$r04_old$;
  replacement text := 'ielts_r04_private.live_password_session(installation, context_v1.owner_id, auth_session)';
begin
 if (length(original)-length(replace(original,old,'')))<>length(old) then
   raise exception 'R04_AUTH_OVERLAY_ANCHOR'; end if;
 execute replace(original,old,replacement);
end
$r04_patch$;
reset role;
revoke create on schema ielts_p063_private from ielts_p063_authority;
revoke ielts_p063_authority from postgres;


-- Preserve function owner, ACL, config, and every other line of canonical body.
grant ielts_p064_authority to postgres with inherit false, set true;
grant create on schema ielts_p064_private to ielts_p064_authority;
set local role ielts_p064_authority;
do $r04_patch$
declare original text := pg_get_functiondef('ielts_p064_private.request_v1(jsonb,text,jsonb)'::regprocedure);
  old text := $r04_old$exists (select from auth.sessions s where s.id = auth_id and s.user_id = owner
        and s.oauth_client_id is null and (s.not_after is null or s.not_after > instant))$r04_old$;
  replacement text := 'ielts_r04_private.live_password_session(installation, owner, auth_id)';
begin
 if (length(original)-length(replace(original,old,'')))<>length(old) then
   raise exception 'R04_AUTH_OVERLAY_ANCHOR'; end if;
 execute replace(original,old,replacement);
end
$r04_patch$;
reset role;
revoke create on schema ielts_p064_private from ielts_p064_authority;
revoke ielts_p064_authority from postgres;


-- Preserve function owner, ACL, config, and every other line of canonical body.
grant ielts_p065_executor to postgres with inherit false, set true;
grant create on schema ielts_p065_private to ielts_p065_executor;
set local role ielts_p065_executor;
do $r04_patch$
declare original text := pg_get_functiondef('ielts_p065_private.request_v1(jsonb,text,jsonb)'::regprocedure);
  old text := $r04_old$exists (select from auth.sessions a where (a.id,a.user_id) = (auth_id,owner)
       and a.oauth_client_id is null and (a.not_after is null or a.not_after > clock_timestamp()))$r04_old$;
  replacement text := 'ielts_r04_private.live_password_session(installation, owner, auth_id)';
begin
 if (length(original)-length(replace(original,old,'')))<>length(old) then
   raise exception 'R04_AUTH_OVERLAY_ANCHOR'; end if;
 execute replace(original,old,replacement);
end
$r04_patch$;
reset role;
revoke create on schema ielts_p065_private from ielts_p065_executor;
revoke ielts_p065_executor from postgres;

do $$
begin
 if ielts_r04_private.live_password_session(gen_random_uuid(),'6855d7d4-12b0-49db-a09c-f3f6b35a2d3d',gen_random_uuid())
 or ielts_r04_private.live_password_session(gen_random_uuid(),gen_random_uuid(),gen_random_uuid())
 or ielts_r04_private.live_password_session(null,null,null)
 or exists(select from pg_roles where rolname in ('ielts_r04_ingress','ielts_r04_save','ielts_r04_settings'))
 or exists(select from (values ('anon'),('authenticated'),('service_role'),('ielts_p063_ingress'),('ielts_p064_save'),('ielts_p064_settings')) a(role_name)
   where has_schema_privilege(a.role_name,'ielts_r04_private','USAGE')
      or has_function_privilege(a.role_name,'ielts_r04_private.live_password_session(uuid,uuid,uuid)','EXECUTE'))
 or not exists(select from pg_proc where oid='ielts_p063_private.context_v1(uuid,uuid,uuid,uuid,bigint)'::regprocedure and pg_get_userbyid(proowner)='ielts_p063_authority' and prosecdef and position('ielts_r04_private.live_password_session(' in prosrc)>0 and position('auth.sessions' in prosrc)=0)
 or not has_function_privilege('ielts_p063_authority','ielts_r04_private.live_password_session(uuid,uuid,uuid)','EXECUTE')
 or (select count(*) from pg_auth_members where member='postgres'::regrole and roleid='ielts_p063_authority'::regrole)<>1
 or not exists(select from pg_auth_members where member='postgres'::regrole and roleid='ielts_p063_authority'::regrole and grantor='supabase_admin'::regrole and admin_option and not inherit_option and not set_option)
 or not exists(select from pg_proc where oid='ielts_p064_private.request_v1(jsonb,text,jsonb)'::regprocedure and pg_get_userbyid(proowner)='ielts_p064_authority' and prosecdef and position('ielts_r04_private.live_password_session(' in prosrc)>0 and position('auth.sessions' in prosrc)=0)
 or not has_function_privilege('ielts_p064_authority','ielts_r04_private.live_password_session(uuid,uuid,uuid)','EXECUTE')
 or (select count(*) from pg_auth_members where member='postgres'::regrole and roleid='ielts_p064_authority'::regrole)<>1
 or not exists(select from pg_auth_members where member='postgres'::regrole and roleid='ielts_p064_authority'::regrole and grantor='supabase_admin'::regrole and admin_option and not inherit_option and not set_option)
 or not exists(select from pg_proc where oid='ielts_p065_private.request_v1(jsonb,text,jsonb)'::regprocedure and pg_get_userbyid(proowner)='ielts_p065_executor' and prosecdef and position('ielts_r04_private.live_password_session(' in prosrc)>0 and position('auth.sessions' in prosrc)=0)
 or not has_function_privilege('ielts_p065_executor','ielts_r04_private.live_password_session(uuid,uuid,uuid)','EXECUTE')
 or (select count(*) from pg_auth_members where member='postgres'::regrole and roleid='ielts_p065_executor'::regrole)<>1
 or not exists(select from pg_auth_members where member='postgres'::regrole and roleid='ielts_p065_executor'::regrole and grantor='supabase_admin'::regrole and admin_option and not inherit_option and not set_option)
 then raise exception 'R04_AUTH_OVERLAY_POSTCONDITION'; end if;
end $$;
-- R04 operator-only read-only catalog gate, after inert P06 baseline.
-- Never use this script as a write authorization or enrollment.
do $$
begin
 if (select count(*) from learner_private.learner_profiles) <> 1
 or exists(select from learner_private.learner_profiles where learner_id<>'6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' or revision<>0)
 or exists(select from learner_private.learning_events)
 or exists(select from ielts_p063_private.contexts)
 or exists(select from ielts_p064_private.enrollments)
 or exists(select from ielts_p065_private.lab_owners)
 or (select count(*) from ielts_p05_private.read_permits)<>2
 or not has_function_privilege('authenticated','ielts_p05_api.retrieve_v1(json)','EXECUTE')
 or has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
 or (select count(*) from pg_class c join pg_namespace n on n.oid=c.relnamespace where n.nspname in ('ielts_p063_private','ielts_p064_private','ielts_p065_private') and c.relkind='r' and c.relrowsecurity and c.relforcerowsecurity)<>15
 or exists(select from pg_class c join pg_namespace n on n.oid=c.relnamespace where n.nspname in ('ielts_p063_private','ielts_p064_private','ielts_p065_private') and c.relkind='r' and (not c.relrowsecurity or not c.relforcerowsecurity))
 or exists(select from pg_namespace n cross join (values ('anon'),('authenticated'),('service_role')) a(role_name) where n.nspname in ('ielts_p063_private','ielts_p064_private','ielts_p065_private') and has_schema_privilege(a.role_name,n.oid,'USAGE'))
 or exists(select from pg_proc p join pg_namespace n on n.oid=p.pronamespace cross join (values ('anon'),('authenticated'),('service_role')) a(role_name) where n.nspname in ('ielts_p063_private','ielts_p064_private','ielts_p065_private') and has_function_privilege(a.role_name,p.oid,'EXECUTE'))
 or (select count(*) from pg_roles where rolname in ('ielts_p063_authority','ielts_p063_ingress','ielts_p064_authority','ielts_p064_save','ielts_p064_settings','ielts_p065_executor') and not rolcanlogin and not rolbypassrls and not rolsuper)<>6
 then raise exception 'R04_INERT_GATE_FAILED'; end if;
end $$;
select 'PASS_R04_INERT_GATE' as result;

