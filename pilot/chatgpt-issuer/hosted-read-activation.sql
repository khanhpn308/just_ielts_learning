-- Single hosted synthetic pilot. Run only after hosted-auth-boundary.sql.
do $$
begin
 if not exists(select from auth.users where id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' and email='pilot-learner@example.com' and email_confirmed_at is not null and not is_anonymous)
 or (select count(*) from auth.users)<>1
 or exists(select from learner_private.learner_profiles)
 or exists(select from learner_private.learning_events)
 or exists(select from ielts_p03_private.synthetic_deployment)
 or exists(select from ielts_p05_private.installation)
 or exists(select from ielts_p05_private.read_permits)
 or not exists(select from pg_proc where oid=to_regprocedure('ielts_p03_private.r03_live_password_owner()') and prosecdef)
 or has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
 then raise exception 'requires isolated inert R03 pilot'; end if;
end $$;
insert into learner_private.learner_profiles(learner_id,timezone,target_band) values ('6855d7d4-12b0-49db-a09c-f3f6b35a2d3d','Asia/Ho_Chi_Minh',7.5);
insert into ielts_p03_private.synthetic_deployment(issuer) values ('https://lltwknjrtxqmsosmjuwv.supabase.co/auth/v1');
insert into ielts_p05_private.installation(installation_id,cursor_key) values(gen_random_uuid(),extensions.gen_random_bytes(32));
insert into ielts_p05_private.read_permits(learner_id,operation,allow_large_page)
select '6855d7d4-12b0-49db-a09c-f3f6b35a2d3d',op,false from unnest(array['get_my_profile','get_progress_summary']) op;
grant usage on schema ielts_p05_api to authenticated;
grant ielts_p05_reader to postgres with inherit false,set true;
set local role ielts_p05_reader;
grant execute on function ielts_p05_api.retrieve_v1(json) to authenticated;
reset role;
grant ielts_p05_reader to postgres with inherit false,set false;
do $$
begin
 if has_function_privilege('anon','ielts_p05_api.retrieve_v1(json)','EXECUTE')
 or has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
 or (select count(*) from ielts_p05_private.read_permits)<>2
 or exists(select from ielts_p03_private.synthetic_permissions where can_write)
 then raise exception 'unexpected privileges'; end if;
end $$;
