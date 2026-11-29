-- The runner applies this only to a disposable, local, synthetic installation.
do $$
begin
  if current_database() <> 'postgres' or not exists (
     select from ielts_p03_private.synthetic_deployment where issuer = 'http://p03-synthetic.invalid/auth'
  ) then raise exception 'local lab required'; end if;
end
$$;
insert into ielts_p05_private.installation (installation_id,cursor_key)
values (gen_random_uuid(),extensions.gen_random_bytes(32));
insert into ielts_p05_private.read_permits (learner_id,operation,allow_large_page)
select p.learner_id,o.name,p.timezone = 'Asia/Ho_Chi_Minh'
from learner_private.learner_profiles p cross join unnest(array[
  'get_due_reviews','get_item_state','list_studied_items','get_recent_vocabulary',
  'get_review_history','get_frequently_forgotten_items','get_open_errors','get_recurring_errors',
  'get_error_history','get_my_sessions','get_session_summary','get_learning_roadmap',
  'get_progress_summary','get_attempt_history','get_my_profile','get_event_receipt'
]) o(name);
grant usage on schema ielts_p05_api to authenticated;
grant ielts_p05_reader to postgres with inherit false, set true;
set local role ielts_p05_reader;
grant execute on function ielts_p05_api.retrieve_v1(json) to authenticated;
reset role;
grant ielts_p05_reader to postgres with inherit false, set false;
