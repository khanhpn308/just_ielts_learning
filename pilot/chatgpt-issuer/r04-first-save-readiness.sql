-- R04.7C.4: read-only checklist for a future isolated first save.
-- Do not create a settings login or grant additional read operations here.
with expected(operation) as (values ('get_my_profile'),('get_session_summary'),('get_item_state'),('get_event_receipt')),
 perms as (
 select e.operation,exists(select from ielts_p05_private.read_permits p
 where p.learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' and p.operation=e.operation) as permitted
 from expected e
)
select (select jsonb_object_agg(operation,permitted) from perms) as required_private_readback,
 (select count(*) from ielts_p064_private.enrollments) as enrollments,
 (select count(*) from ielts_p063_private.contexts) as contexts,
 (select count(*) from ielts_p065_private.lab_owners) as pilot_owners,
 (select count(*) from learner_private.source_refs) as source_refs,
 (select count(*) from learner_private.learning_events) as events,
 (select count(*) from learner_private.study_sessions) as sessions,
 (select max(revision) from learner_private.learner_profiles) as revision,
 (select count(*) from ielts_p03_private.synthetic_permissions) as synthetic_permissions,
 exists(select from ielts_p03_private.synthetic_permissions where learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' and can_read_receipts and not can_write) as receipt_only_permission,
 exists(select from ielts_p03_private.synthetic_permissions where can_write) as synthetic_write_permission,
 (select count(*) from ielts_p03_private.synthetic_save_intents) as synthetic_intents,
 has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE') as direct_write_enabled,
 case when not (select bool_and(permitted) from perms) or not exists(select from ielts_p03_private.synthetic_permissions where learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' and can_read_receipts and not can_write) then 'BLOCKED_PRIVATE_READBACK_PERMITS'
 else 'READBACK_PERMITS_PRESENT_NOT_WRITE_AUTHORIZED' end as readback_status;
