-- The P03 API grants and evidence data exist only in this disposable installation.
insert into ielts_p03_private.synthetic_deployment (issuer) values ('http://p03-synthetic.invalid/auth');
insert into learner_private.policy_versions
  (policy_version,contract_version,reducer_version,intervals_days,policy_status)
values ('p03-synthetic-v1',1,'p03-project-v1',array[1,2,3,7,16,30]::smallint[],'draft');

insert into learner_private.learner_profiles (learner_id,timezone)
select id,case email when 'p02-a@example.invalid' then 'Asia/Ho_Chi_Minh' else 'Pacific/Auckland' end
from auth.users where email in ('p02-a@example.invalid','p02-b@example.invalid');

insert into ielts_p03_private.synthetic_permissions (learner_id,can_write,can_read_receipts)
select learner_id, true, true from learner_private.learner_profiles;
insert into learner_private.source_refs
  (learner_id,source_ref_id,ref_kind,user_material_id,verification,evidence_locator)
select id,'a0a00000-0000-4000-8000-000000000001','user_material','P03-UNIT-FIXTURE',
  'provisional','fixture/worksheet'
from auth.users where email = 'p02-a@example.invalid';
insert into learner_private.source_refs
  (learner_id,source_ref_id,ref_kind,user_material_id,verification,evidence_locator)
select id,'a0a00000-0000-4000-8000-000000000002','user_material','P03-REVIEW-FIXTURE',
  'unverified','fixture/review'
from auth.users where email = 'p02-a@example.invalid';
insert into ielts_p03_private.synthetic_source_scopes
  (learner_id,source_ref_id,track_id,unit_key,topic_id,practice_scope,required_item_ids)
select learner_id,source_ref_id,'P03-TRACK','P03-UNIT','P03-TOPIC','P03-SCOPE',array['Q1','Q2']
from learner_private.source_refs where user_material_id = 'P03-UNIT-FIXTURE';

grant usage on schema ielts_p03_api to authenticated;
grant ielts_p03_writer to postgres with inherit false, set true;
set local role ielts_p03_writer;
grant execute on function ielts_p03_api.submit_learning_events(json),
  ielts_p03_api.get_event_receipt(uuid), ielts_p03_api.get_my_sessions(uuid) to authenticated;

reset role;
grant ielts_p03_writer to postgres with inherit false, set false;
