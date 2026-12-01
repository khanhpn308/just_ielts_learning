-- R04.7C.2: catalog-only readiness for the first isolated hosted save.
-- No provisioning, enrollment, policy activation or learning data mutation.
-- Run as authorized operator. No credentials or learner content returned.
with counts as (
 select
   (select count(*) from learner_private.learner_profiles) as profiles,
   (select count(*) from learner_private.learner_profiles
      where learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' and revision=0
        and timezone='Asia/Ho_Chi_Minh') as exact_initial_owner,
   (select count(*) from ielts_p063_private.contexts) as contexts,
   (select count(*) from ielts_p064_private.enrollments) as enrollments,
   (select count(*) from ielts_p065_private.lab_owners) as pilot_owners,
   (select count(*) from learner_private.source_refs) as sources,
   (select count(*) from learner_private.study_sessions) as sessions,
   (select count(*) from learner_private.learning_events) as events,
   (select count(*) from pg_roles where rolname in ('ielts_r04_ingress','ielts_r04_save')
      and rolcanlogin and not (rolsuper or rolbypassrls or rolcreaterole or rolcreatedb or rolreplication)) as restricted_logins,
   exists(select from learner_private.policy_versions where policy_version='learning-policy-v1'
     and policy_status='approved') as approved_learning_policy,
   exists(select from learner_private.policy_versions where policy_version='p03-synthetic-v1') as lab_lifecycle_policy_present,
   exists(select from learner_private.policy_versions where policy_version='session-lifecycle-v1'
     and contract_version=1 and reducer_version='session-lifecycle-project-v1' and policy_status='approved')
     as hosted_lifecycle_policy_present,
   coalesce(ielts_p03_private.resolve_reducer('session-lifecycle-v1',1::smallint)='session-lifecycle-project-v1',false)
     as hosted_lifecycle_reducer_resolves,
   has_function_privilege('authenticated','ielts_p05_api.retrieve_v1(json)','EXECUTE') as p05_read_enabled,
   has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE') as direct_write_enabled,
   exists(select from pg_proc where oid=to_regprocedure('ielts_r04_private.live_password_session(uuid,uuid,uuid)')) as native_boundary_present
)
select *, case
 when profiles<>1 or exact_initial_owner<>1 or sessions<>0 or events<>0
   or contexts<>0 or enrollments<>0 or pilot_owners<>0 or sources<>0
   or restricted_logins<>2 or not approved_learning_policy or not p05_read_enabled
   or direct_write_enabled or not native_boundary_present then 'STOP_BASELINE_MISMATCH'
 when not (hosted_lifecycle_policy_present and hosted_lifecycle_reducer_resolves) then 'BLOCKED_LIFECYCLE_POLICY'
 else 'REVIEW_REQUIRED_NOT_WRITE_AUTHORIZED'
 end as readiness
from counts;
