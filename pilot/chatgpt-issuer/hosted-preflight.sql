-- R03 hosted pilot preflight: read-only. Run as the operator, not the tutor.
-- Requires the P01-P05 inert baseline. No changes to managed auth schema.
select (select count(*) from pg_tables where schemaname='learner_private') as canonical_tables,
       (select count(*) from pg_class c join pg_namespace n on n.oid=c.relnamespace
        where n.nspname='learner_private' and c.relkind='r'
          and c.relrowsecurity and c.relforcerowsecurity) as forced_rls_tables,
       (select count(*) from auth.users) as auth_users,
       (select count(*) from learner_private.learner_profiles) as profiles,
       (select count(*) from learner_private.learning_events) as events,
       (select count(*) from ielts_p03_private.synthetic_deployment) as active_deployments,
       (select count(*) from ielts_p05_private.installation) as installations,
       (select count(*) from ielts_p05_private.read_permits) as read_permits,
       has_function_privilege('authenticated','ielts_p05_api.retrieve_v1(json)','execute') as retrieval_enabled,
       has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','execute') as write_enabled;

select rolname,rolcanlogin,rolbypassrls,
       has_schema_privilege(rolname,'auth','USAGE') as auth_usage,
       has_function_privilege(rolname,'auth.uid()','EXECUTE') as auth_uid_execute,
       has_column_privilege(rolname,'auth.sessions','id','SELECT') as auth_session_id_read
from pg_roles where rolname in ('ielts_learner_worker','ielts_p02_reader','ielts_p03_writer','ielts_p05_reader')
order by rolname;

select (select rolname from pg_roles where oid=(select nspowner from pg_namespace where nspname='auth')) as auth_schema_owner,
       (select relrowsecurity from pg_class where oid='auth.sessions'::regclass) as sessions_rls,
       pg_has_role(current_user,'supabase_auth_admin','USAGE') as auth_admin_member,
       has_schema_privilege(current_user,'auth','USAGE WITH GRANT OPTION') as auth_usage_grant,
       has_function_privilege(current_user,'auth.uid()','EXECUTE WITH GRANT OPTION') as uid_grant;
