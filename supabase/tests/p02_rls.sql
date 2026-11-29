begin;
create function pg_temp.must(ok boolean, label text) returns void language plpgsql as $$
begin
  if ok is distinct from true then raise exception 'FAIL %', label; end if;
  raise notice 'PASS %', label;
end
$$;
create function pg_temp.reject(statement text, expected_state text, label text) returns void
language plpgsql as $$
begin
  execute statement;
  raise exception 'FAIL %, expected SQLSTATE %', label, expected_state;
exception when others then
  if sqlstate <> expected_state then raise; end if;
  raise notice 'PASS % (SQLSTATE %)', label, expected_state;
end
$$;
select set_config('p02.a', id::text, true) from auth.users where email = 'p02-a@example.invalid' \gset
select set_config('p02.b', id::text, true) from auth.users where email = 'p02-b@example.invalid' \gset
select pg_temp.must(count(*) = 2, 'operator sees both profiles') from learner_private.learner_profiles;

-- Scoped equivalent advisor checks. Check effective grants, including inherited ACLs.
do $$
declare
  role_name text;
  target record;
  scopes text[] := array['anon','authenticated','authenticator','service_role'];
begin
  foreach role_name in array scopes loop
    perform pg_temp.must(not has_schema_privilege(role_name, 'learner_private', 'USAGE, CREATE'),
                         role_name || ' private schema access denied');
    for target in select oid, relname from pg_class where relnamespace = 'learner_private'::regnamespace and relkind = 'r'
    loop
      if has_table_privilege(role_name, target.oid, 'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER,MAINTAIN')
         or has_any_column_privilege(role_name, target.oid, 'SELECT,INSERT,UPDATE,REFERENCES') then
        raise exception 'unexpected effective table privilege for % on %', role_name, target.relname;
      end if;
    end loop;
  end loop;
  perform pg_temp.must(not exists (
    select from pg_class where relnamespace in ('learner_private'::regnamespace, 'ielts_p02_api'::regnamespace)
      and relkind in ('v','m','S')
  ), 'no views, materialized views or sequences in P02 schemas');
  perform pg_temp.must(not exists (
    select from pg_class where relnamespace = 'learner_private'::regnamespace and relkind = 'r'
      and relname <> 'policy_versions' and not (relrowsecurity and relforcerowsecurity)
  ), 'all personal tables have forced RLS');
  perform pg_temp.must(not exists (
    select from pg_proc p cross join lateral aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a
    where p.pronamespace in ('learner_private'::regnamespace, 'ielts_p02_api'::regnamespace)
      and a.grantee = 0 and a.privilege_type = 'EXECUTE'
  ), 'no PUBLIC execution in either learner schema');
  perform pg_temp.must(not exists (
    select from pg_proc where pronamespace = 'learner_private'::regnamespace and prosecdef
  ), 'all private helpers use invoker security');
  perform pg_temp.must(
    (select count(*) = 2 and bool_and(prosecdef and proowner = 'ielts_p02_reader'::regrole
      and proconfig = array['search_path=pg_catalog'])
     from pg_proc where pronamespace = 'ielts_p02_api'::regnamespace),
    'exactly two fixed-search-path definer RPCs under the reader');
  perform pg_temp.must(not exists (
    select from pg_roles where rolname in ('ielts_learner_worker','ielts_p02_reader')
      and (rolcanlogin or rolinherit or rolbypassrls or rolsuper or rolcreaterole or rolcreatedb or rolreplication)
  ), 'worker and reader are constrained NOLOGIN roles');
  perform pg_temp.must(not exists (
    select from pg_roles client cross join pg_roles privileged
    where client.rolname in ('authenticator','anon','authenticated','ielts_learner_worker','ielts_p02_reader')
      and (privileged.rolbypassrls or privileged.rolsuper
           or privileged.rolname in ('ielts_learner_worker','ielts_p02_reader'))
      and client.oid <> privileged.oid
      and (pg_has_role(client.oid, privileged.oid, 'SET') or pg_has_role(client.oid, privileged.oid, 'USAGE'))
  -- authenticator legitimately SETs service_role; it belongs to the trusted platform.
  and not (client.rolname = 'authenticator' and privileged.rolname = 'service_role')
  ), 'no unexpected membership reaches privileged or internal roles');
end
$$;

set local role anon;
select pg_temp.reject('select * from learner_private.learner_profiles','42501','anon private schema');
select pg_temp.reject('select ielts_p02_api.get_my_profile()','42501','anon RPC');
set local role authenticated;
select pg_temp.reject('select * from learner_private.learner_profiles','42501','authenticated direct read');
select pg_temp.reject('create table ielts_p02_api.denied (id int)','42501','authenticated API DDL');
select pg_temp.reject('create table learner_private.denied (id int)','42501','authenticated private DDL');
select pg_temp.reject('select learner_private.get_event_receipt(null)','42501','authenticated private helper');
set local role service_role;
select pg_temp.reject('select * from learner_private.learner_profiles','42501','service role has bypass but lacks private grants');

set local role ielts_p02_reader;
select pg_temp.must(count(*) = 0,'RPC reader without verified subject sees no profiles') from
  (select learner_id from learner_private.learner_profiles) p;
select pg_temp.reject('select payload from learner_private.learning_events','42501','RPC reader raw event payload denied');
select pg_temp.reject('update learner_private.learning_events set payload = payload','42501','RPC reader ledger update denied');
select pg_temp.reject('delete from learner_private.learning_events','42501','RPC reader ledger delete denied');
select pg_temp.reject('insert into learner_private.submission_batches default values','42501','RPC reader insert denied');
select pg_temp.reject('create table learner_private.denied (id int)','42501','RPC reader DDL denied');

-- Worker is dormant. Exercise USING and WITH CHECK under its real PostgreSQL grants.
set local role ielts_learner_worker;
select pg_temp.must(count(*) = 0,'worker with no context sees no profiles') from learner_private.learner_profiles;
do $$
declare
  tbl text;
  actor uuid;
  own_rows int;
  other_rows int;
begin
  foreach actor in array array[current_setting('p02.a')::uuid,current_setting('p02.b')::uuid] loop
    perform set_config('request.jwt.claims', jsonb_build_object('sub', actor)::text, true);
    for tbl in select tablename from pg_tables where schemaname = 'learner_private'
      and tablename not in ('policy_versions','import_batches') order by tablename
    loop
      execute format('select count(*) filter (where learner_id = $1), count(*) filter (where learner_id <> $1)
                      from learner_private.%I', tbl) into own_rows, other_rows using actor;
      perform pg_temp.must(own_rows = 1 and other_rows = 0, 'worker A/B owner isolation ' || tbl);
    end loop;
  end loop;
end
$$;
select pg_temp.reject('select * from learner_private.import_batches','42501','worker import ACL denies access');
select pg_temp.reject('update learner_private.learning_events set payload = payload','42501','worker ledger update denied');
select pg_temp.reject('delete from learner_private.learning_events','42501','worker ledger delete denied');
select pg_temp.reject($q$insert into learner_private.track_state (learner_id, track_id, revision)
  values (current_setting('p02.a')::uuid, 'DENIED', 1)$q$, '42501', 'worker cross-owner INSERT fails WITH CHECK');
select pg_temp.reject($q$update learner_private.track_state set learner_id = current_setting('p02.a')::uuid$q$,
  '42501', 'worker ownership reassignment fails WITH CHECK');
with changed as (update learner_private.track_state set revision = 2
  where learner_id = current_setting('p02.a')::uuid returning 1)
select pg_temp.must(count(*) = 0, 'worker cross-owner UPDATE filtered by USING') from changed;
with changed as (update learner_private.track_state set revision = 2 returning 1)
select pg_temp.must(count(*) = 1, 'worker own UPDATE succeeds') from changed;
select pg_temp.reject('delete from learner_private.track_state','42501','worker DELETE denied by ACL');

-- Test the import policy in isolation after confirming that its normal ACL already denies reads.
reset role;
grant select on learner_private.import_batches to ielts_learner_worker;
set local role ielts_learner_worker;
select pg_temp.must(count(*) = 1 and bool_and(learner_id = current_setting('p02.b')::uuid),
  'worker B import policy under temporary test-only SELECT') from learner_private.import_batches;
select set_config('request.jwt.claims', jsonb_build_object('sub', current_setting('p02.a'))::text, true) \gset
select pg_temp.must(count(*) = 1 and bool_and(learner_id = current_setting('p02.a')::uuid),
  'worker A import policy under temporary test-only SELECT') from learner_private.import_batches;
rollback;
