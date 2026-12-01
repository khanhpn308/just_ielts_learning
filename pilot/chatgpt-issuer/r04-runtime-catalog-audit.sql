-- R04.3C.5: read-only catalog diagnostics. No provisioning or activation.
-- PASS is a catalog result, not a physical-login or TLS qualification.
with expected(role_name, group_name, login_required, allowed_functions) as (
  values
    ('ielts_p063_ingress', null::text, false, array[
      'ielts_p063_private.attest_v1(uuid,uuid,uuid,uuid,bigint,jsonb)',
      'ielts_p063_private.context_v1(uuid,uuid,uuid,uuid,bigint)',
      'ielts_p063_private.evidence_v1(uuid,uuid,uuid,uuid,bigint,uuid)']),
    ('ielts_p064_save', null::text, false, array[
      'ielts_p064_private.request_v1(jsonb,text,jsonb)',
      'ielts_p065_private.request_v1(jsonb,text,jsonb)']),
    ('ielts_r04_ingress', 'ielts_p063_ingress', true, array[
      'ielts_p063_private.attest_v1(uuid,uuid,uuid,uuid,bigint,jsonb)',
      'ielts_p063_private.context_v1(uuid,uuid,uuid,uuid,bigint)',
      'ielts_p063_private.evidence_v1(uuid,uuid,uuid,uuid,bigint,uuid)']),
    ('ielts_r04_save', 'ielts_p064_save', true, array[
      'ielts_p064_private.request_v1(jsonb,text,jsonb)',
      'ielts_p065_private.request_v1(jsonb,text,jsonb)'])
), checks as (
  select e.role_name, r.oid is not null as present,
    r.rolcanlogin = e.login_required and not
      (r.rolsuper or r.rolbypassrls or r.rolcreaterole or r.rolcreatedb or r.rolreplication)
      as role_flags_ok,
    case when r.oid is null then false
      when e.group_name is null then not exists
        (select from pg_auth_members m where m.member=r.oid)
      else (select count(*) from pg_auth_members m where m.member=r.oid)=1
        and exists (select from pg_auth_members m join pg_roles g on g.oid=m.roleid
          where m.member=r.oid and g.rolname=e.group_name and m.inherit_option
            and not m.admin_option and not m.set_option)
      end as membership_ok,
    case when r.oid is null then false else
      not exists(select from unnest(e.allowed_functions) f
        where to_regprocedure(f) is null or not has_function_privilege(r.oid,to_regprocedure(f),'EXECUTE'))
      and not exists(select from pg_proc p join pg_namespace n on n.oid=p.pronamespace
        where n.nspname in ('ielts_p063_private','ielts_p064_private','ielts_p065_private','ielts_r04_private')
        and has_function_privilege(r.oid,p.oid,'EXECUTE')
        and not (p.oid=any(array(select to_regprocedure(f)::oid from unnest(e.allowed_functions) f))))
      end as function_acl_ok,
    case when r.oid is null then false else not exists(
      select from pg_class c join pg_namespace n on n.oid=c.relnamespace
      where n.nspname in ('learner_private','ielts_p03_private','ielts_p04_private','ielts_p05_private',
        'ielts_p063_private','ielts_p064_private','ielts_p065_private','ielts_r04_private','auth')
      and case when c.relkind in ('r','p','v','m','f') then
        has_table_privilege(r.oid,c.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
        or has_any_column_privilege(r.oid,c.oid,'SELECT,INSERT,UPDATE,REFERENCES')
      when c.relkind='S' then has_sequence_privilege(r.oid,c.oid,'USAGE,SELECT,UPDATE')
      else false end) end as relation_acl_ok
  from expected e left join pg_roles r on r.rolname=e.role_name
)
select *, case when not present then 'BLOCKED_MISSING_ROLE'
  when role_flags_ok and membership_ok and function_acl_ok and relation_acl_ok then 'PASS_CATALOG_ONLY'
  else 'FAIL_CATALOG' end as result
from checks order by role_name;
