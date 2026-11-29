-- Execute only in the isolated GoTrue lab, as the Auth schema owner.
grant usage on schema auth to ielts_p05_reader;
grant execute on function auth.uid() to ielts_p05_reader;
grant select (id, user_id, oauth_client_id, not_after) on auth.sessions to ielts_p05_reader;
create policy p05_active_password_session on auth.sessions for select to ielts_p05_reader
  using (user_id = (select auth.uid()) and oauth_client_id is null);
