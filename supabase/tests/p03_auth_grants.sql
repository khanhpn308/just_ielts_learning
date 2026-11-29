-- Execute as the Auth schema owner after GoTrue initializes its schema.
grant usage on schema auth to ielts_p03_writer;
grant execute on function auth.uid() to ielts_p03_writer;
grant select (id, user_id, oauth_client_id, not_after) on auth.sessions to ielts_p03_writer;
create policy p03_active_password_session on auth.sessions for select to ielts_p03_writer
  using (user_id = (select auth.uid()) and oauth_client_id is null);

-- Apply to the isolated REST connection. Production and P02 settings are unaffected.
alter role authenticator set statement_timeout = '5s';
