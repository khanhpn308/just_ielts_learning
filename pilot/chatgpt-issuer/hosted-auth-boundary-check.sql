-- Operator-only rollback assertions. No synthetic Auth session insertion.
do $$
declare found_rows integer; pilot_id uuid;
begin
  select id into strict pilot_id from auth.users where email='pilot-learner@example.com' and email_confirmed_at is not null;
  begin
    if exists (select from learner_private.learner_profiles) or exists (select from auth.sessions where user_id=pilot_id)
      then raise exception 'pilot must have no profiles or live sessions'; end if;
    insert into learner_private.learner_profiles (learner_id,timezone,target_band) values (pilot_id,'Asia/Ho_Chi_Minh',7.5);
    insert into ielts_p03_private.synthetic_deployment(issuer) values ('https://lltwknjrtxqmsosmjuwv.supabase.co/auth/v1');
    grant ielts_p05_reader to postgres with inherit false, set true;
    perform set_config('request.jwt.claims',jsonb_build_object('sub',pilot_id,'role','authenticated','aud','authenticated','iss','https://lltwknjrtxqmsosmjuwv.supabase.co/auth/v1','session_id','00000000-0000-4000-8000-000000000001','exp',extract(epoch from now())+300,'is_anonymous',false)::text,true);
    set local role ielts_p05_reader;
    select count(learner_id) into found_rows from learner_private.learner_profiles;
    if found_rows <> 1 then raise exception 'own RLS mismatch'; end if;
    if ielts_p03_private.authorized_owner() is not null then raise exception 'nonexistent session accepted'; end if;
    perform set_config('request.jwt.claims','{"sub":"00000000-0000-4000-8000-000000000001","role":"authenticated"}',true);
    select count(learner_id) into found_rows from learner_private.learner_profiles;
    if found_rows <> 0 then raise exception 'foreign RLS mismatch'; end if;
    if ielts_p03_private.authorized_owner() is not null then raise exception 'invalid claims accepted'; end if;
    reset role;
    raise sqlstate 'P0399' using message='rollback_only_success';
  exception when sqlstate 'P0399' then null;
  end;
end $$;
select 'PASS_ROLLBACK_ONLY_HOSTED_AUTH_BOUNDARY' as result,
  (select count(*) from learner_private.learner_profiles) as profiles,
  (select count(*) from ielts_p03_private.synthetic_deployment) as deployments;
