-- Execute as the Auth schema owner in the disposable lab only.
grant usage on schema auth to ielts_p064_authority;
grant select (id, user_id, oauth_client_id, not_after) on auth.sessions to ielts_p064_authority;
create policy p064_native_session on auth.sessions for select to ielts_p064_authority
  using (oauth_client_id is null and ielts_p064_private.scoped_owner(user_id));
