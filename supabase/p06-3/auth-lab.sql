-- Execute as the Auth schema owner, inside the disposable GoTrue lab only.
grant usage on schema auth to ielts_p063_authority;
grant select (id, user_id, oauth_client_id, not_after) on auth.sessions to ielts_p063_authority;
create policy p063_ingress_session on auth.sessions for select to ielts_p063_authority
  using (oauth_client_id is null and exists (select from ielts_p063_private.contexts b
    where b.owner_id = auth.sessions.user_id and b.ingress = session_user));
