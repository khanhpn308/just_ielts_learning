\pset pager off
select rolname, rolcanlogin, rolinherit, rolbypassrls, rolsuper, rolcreaterole, rolcreatedb, rolreplication
from pg_roles
where rolname in ('postgres','authenticator','anon','authenticated','service_role',
                  'ielts_learner_worker','ielts_p02_reader')
order by rolname;

select member.rolname as member, granted.rolname as granted,
       m.admin_option, m.inherit_option, m.set_option
from pg_auth_members m
join pg_roles member on member.oid = m.member
join pg_roles granted on granted.oid = m.roleid
where member.rolname in ('postgres','authenticator','anon','authenticated','service_role',
                         'ielts_learner_worker','ielts_p02_reader')
   or granted.rolname in ('ielts_learner_worker','ielts_p02_reader')
order by 1,2;

select nspname, nspowner::regrole as owner, nspacl
from pg_namespace where nspname in ('learner_private','ielts_p02_api','auth','public')
order by nspname;
select c.relname, c.relowner::regrole as owner, c.relrowsecurity, c.relforcerowsecurity, c.relacl
from pg_class c join pg_namespace n on n.oid = c.relnamespace
where n.nspname in ('learner_private','ielts_p02_api') and c.relkind in ('r','v','m','S')
order by c.relname;
select c.relname, a.attname, a.attacl
from pg_attribute a join pg_class c on c.oid = a.attrelid
where c.relnamespace = 'learner_private'::regnamespace and a.attacl is not null
order by 1,2;
select p.oid::regprocedure as signature, p.proowner::regrole as owner, p.prosecdef, p.proconfig, p.proacl
from pg_proc p join pg_namespace n on n.oid = p.pronamespace
where n.nspname in ('learner_private','ielts_p02_api') or p.oid = 'auth.uid()'::regprocedure
order by 1;
select defaclrole::regrole as creator, coalesce(nspname,'(global)') as schema,
       defaclobjtype, defaclacl
from pg_default_acl left join pg_namespace on defaclnamespace = pg_namespace.oid
where defaclnamespace = 0 or nspname in ('learner_private','ielts_p02_api','public','auth')
order by 1,2,3;
select schemaname, tablename, policyname, roles, cmd, qual, with_check from pg_policies
where schemaname = 'learner_private' order by tablename, policyname;
