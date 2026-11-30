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
