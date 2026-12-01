-- R04.7C.4 read-only baseline/post-deployment audit for the dedicated pilot.
-- Does not authorize deployment or change privileges.
with expected(signature,baseline_md5,candidate_md5,owner_name,is_definer) as (
 values
 ('ielts_p03_private.project_v1(learner_private.learning_events)','2f6e4d30e7f1b51dee36ee6007eb719a','96f7049918c97b0ffc2af5836470423c','postgres',false),
 ('ielts_p03_private.resolve_reducer(text,smallint)','5cae8e2e93ec4002a4d0b9091e06dd21','2288ad0e5b9ab4dd72088e07a228d273','postgres',false),
 ('ielts_p03_private.project_versioned(learner_private.learning_events,jsonb,boolean)','a27da28d4c212be3bd1a957a281b7a5a','22e5f11f9c583d8ec652a89cae1a3676','postgres',false),
 ('ielts_p064_private.request_v1(jsonb,text,jsonb)','f4c1ca5993b1a123193195f7588a4590','21b485951b70d23f9afaf28337cdf033','ielts_p064_authority',true)
)
select e.signature, md5(p.prosrc) as actual_md5,
 case when md5(p.prosrc)=e.baseline_md5 then 'BASELINE_MATCH'
      when md5(p.prosrc)=e.candidate_md5 then 'CANDIDATE_MATCH'
      else 'STOP_BODY_MISMATCH' end as body_status,
 coalesce(pg_get_userbyid(p.proowner)=e.owner_name and p.prosecdef=e.is_definer,false) as owner_and_security_match,
 p.proacl::text as acl, p.proconfig,
 case when e.is_definer then coalesce(position('ielts_r04_private.live_password_session(installation, owner, auth_id)' in p.prosrc)>0
     and position('auth.sessions' in p.prosrc)=0,false) else true end as native_guard_preserved
from expected e left join pg_proc p on p.oid=to_regprocedure(e.signature)
order by e.signature;
