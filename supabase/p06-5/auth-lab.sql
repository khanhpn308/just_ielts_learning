-- Apply as the Auth schema owner after creating the disposable P06.5 schema.
grant usage on schema auth to ielts_p065_executor;
grant select (id,user_id,oauth_client_id,not_after) on auth.sessions to ielts_p065_executor;
create policy p065_native_session on auth.sessions for select to ielts_p065_executor
  using (oauth_client_id is null and ielts_p065_private.save_owner(user_id));
