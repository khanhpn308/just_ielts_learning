set local search_path = learner_private, public;
set constraints all immediate;

create function pg_temp.must(check_passed boolean, label text) returns void language plpgsql as $$
begin
  if check_passed is distinct from true then raise exception 'failed: %', label; end if;
  raise notice 'pass: %', label;
end
$$;

create function pg_temp.reject(statement text, expected_state text, label text) returns void
language plpgsql as $$
begin
  execute statement;
  raise exception 'unexpected success: %', label;
exception when others then
  if sqlstate <> expected_state then raise; end if;
  raise notice 'pass: % (% rejected)', label, sqlstate;
end
$$;

create function pg_temp.u(n integer) returns uuid language sql immutable as $$
  select ('00000000-0000-4000-8000-' || lpad(n::text, 12, '0'))::uuid
$$;
create function pg_temp.event(event_number integer, kind learner_private.event_kind,
  data jsonb, expected bigint, owner_number integer default 1,
  session_number integer default 10, source_number integer default 20,
  recorded timestamptz default '2026-11-28 17:00+00', day date default '2026-11-29',
  imported uuid default null, override_hash bytea default null)
returns void language sql as $$
  insert into learner_private.learning_events
    (learner_id, event_id, batch_id, batch_position, event_type, contract_version, policy_version,
     observed_at, local_date, timezone, utc_offset_seconds, session_id, source_ref_id, expected_revision,
     committed_revision, commit_sequence, payload, payload_hash, consent_basis, consent_version, import_id)
  values
    (pg_temp.u(owner_number), pg_temp.u(event_number), pg_temp.u(30), expected + 1, kind, 1, 'srs-v1-draft',
     recorded, day, case when recorded is not null then 'Asia/Ho_Chi_Minh' end,
     case when recorded is not null then 25200 end, pg_temp.u(session_number), pg_temp.u(source_number),
     expected, expected + 1, expected + 1, data, coalesce(override_hash, sha256(convert_to(data::text,'UTF8'))),
     case when imported is null then 'explicit'::learner_private.consent_basis
          else 'operator_import'::learner_private.consent_basis end, 0, imported)
$$;

insert into auth.users values (pg_temp.u(1)), (pg_temp.u(2));
insert into learner_profiles (learner_id, timezone) select id, 'Asia/Ho_Chi_Minh' from auth.users;
insert into submission_batches (learner_id, batch_id, event_count)
  values (pg_temp.u(1),pg_temp.u(30),9), (pg_temp.u(2),pg_temp.u(30),1);
insert into source_refs (learner_id, source_ref_id, ref_kind, user_material_id, verification)
  values (pg_temp.u(1),pg_temp.u(20),'user_material','SYNTH-A','unverified'),
         (pg_temp.u(1),pg_temp.u(21),'user_material','SYNTH-B','provisional');
select pg_temp.reject($q$insert into source_refs
  (learner_id, source_ref_id, ref_kind, user_material_id, verification)
  values (pg_temp.u(1),pg_temp.u(22),'user_material','SYNTH-B','provisional')$q$,
  '23505','duplicate source identity with null optional fields');

insert into study_sessions (learner_id,session_id,opened_at,local_date,timezone,skill,status,revision)
  values (pg_temp.u(1),pg_temp.u(10),'2026-11-28 17:00+00','2026-11-29','Asia/Ho_Chi_Minh','vocabulary','active',1),
         (pg_temp.u(1),pg_temp.u(11),'2026-11-29 03:00+00','2026-11-29','Asia/Ho_Chi_Minh','vocabulary','paused',1),
         (pg_temp.u(2),pg_temp.u(12),'2026-11-28 17:00+00','2026-11-29','Asia/Ho_Chi_Minh','vocabulary','active',1);
insert into learning_items (learner_id,entry_key,expression,normalized_expression,normalization_version,
                            pos,sense_key,kind,first_studied_date,first_session_id)
  values (pg_temp.u(1),'bank|noun|river','bank','bank','v1','noun','river','vocabulary','2026-11-29',pg_temp.u(10)),
         (pg_temp.u(1),'bank|noun|finance','bank','bank','v1','noun','finance','vocabulary','2026-11-29',pg_temp.u(11)),
         (pg_temp.u(1),'x%25%7Cy|noun|test','x%|y','x%|y','v1','noun','test','vocabulary','2026-11-29',pg_temp.u(10));
select pg_temp.must(count(*) = 2 and count(distinct first_session_id) = 2, 'different senses and same-day session separation')
  from learning_items where normalized_expression = 'bank' and first_studied_date = '2026-11-29';
select pg_temp.reject($q$insert into learning_items select * from learning_items where entry_key = 'bank|noun|river'$q$,
  '23505','duplicate vocabulary identity');
select pg_temp.reject($q$update learning_items set entry_key = 'different|noun|test' where entry_key = 'x%25%7Cy|noun|test'$q$,
  '23514','entry key must match escaped components');
select pg_temp.reject($q$update learning_items set first_session_id = pg_temp.u(999) where entry_key = 'bank|noun|river'$q$,
  '23503','missing session FK');
select pg_temp.reject($q$update learning_items set first_session_id = pg_temp.u(12) where entry_key = 'bank|noun|river'$q$,
  '23503','cross-learner session FK');

select pg_temp.event(100,'ITEM_INTRODUCED',
  '{"entry_key":"bank|noun|river","expression":"bank","normalized_expression":"bank","pos":"noun","sense_key":"river",
    "normalization_version":"v1","kind":"vocabulary","schedule_requested":true}',0);
select pg_temp.event(101,'ITEM_REENCOUNTERED','{"entry_key":"bank|noun|river","evidence_type":"exercise"}',1,1,11,21);
insert into item_sources values (pg_temp.u(1),'bank|noun|river',pg_temp.u(20),pg_temp.u(100),'introduction'),
                                (pg_temp.u(1),'bank|noun|river',pg_temp.u(21),pg_temp.u(101),'exercise');
select pg_temp.must(count(*) = 2, 'multiple sources for one identity') from item_sources;
select pg_temp.must(count(*) filter (where event_type = 'ITEM_INTRODUCED') = 1
  and count(*) filter (where event_type = 'ITEM_REENCOUNTERED') = 1
  and count(distinct session_id) = 2,'introduction and re-encounter in separate sessions')
  from learning_events where entry_key = 'bank|noun|river';
select pg_temp.reject($q$select pg_temp.event(109,'ITEM_INTRODUCED',
  (select payload from learning_events where event_id = pg_temp.u(100)),2)$q$,
  '23505','second first introduction');
select pg_temp.reject($q$select pg_temp.event(101,'ITEM_REENCOUNTERED',
  '{"entry_key":"bank|noun|river","evidence_type":"exercise"}',2)$q$,
  '23505','duplicate event ID with identical payload');
select pg_temp.reject($q$select pg_temp.event(101,'ITEM_REENCOUNTERED',
  '{"entry_key":"bank|noun|river","evidence_type":"changed"}',2)$q$,
  '23505','duplicate event ID with changed payload');
select pg_temp.reject($q$select pg_temp.event(102,'ITEM_REENCOUNTERED',
  '{"entry_key":"bank|noun|river","evidence_type":"exercise"}',2,override_hash => sha256(convert_to('{}','UTF8')))$q$,
  '23514','incorrect payload hash');
select pg_temp.reject($q$select pg_temp.event(102,'ITEM_REENCOUNTERED','{"entry_key":"bank|noun|river","evidence_type":5}',2)$q$,
  '23514','invalid event payload field type');
select pg_temp.reject($q$select pg_temp.event(102,'ITEM_REENCOUNTERED','{"entry_key":"bank|noun|river","evidence_type":"ok","extra":true}',2)$q$,
  '23514','unknown event payload field');
select pg_temp.reject($q$select pg_temp.event(102,'ITEM_REENCOUNTERED','{"entry_key":"missing|noun|sense","evidence_type":"ok"}',2)$q$,
  '23503','unknown item event target');
select pg_temp.reject($q$select pg_temp.event(102,'SESSION_RESUMED','{}',2,session_number => 999)$q$,
  '23503','invalid session event target');
select pg_temp.reject($q$select pg_temp.event(102,'SESSION_RESUMED','{}',2,day => '2026-11-28')$q$,
  '23514','invalid local day at midnight');
select pg_temp.event(102,'SESSION_OPENED','{"skill":"vocabulary","activity_type":"lesson","environment":"synthetic"}',
  2,recorded => '2026-11-28 16:59:59+00',day => '2026-11-28');
select pg_temp.must(count(distinct local_date)=2 and count(distinct (observed_at at time zone 'UTC')::date)=1,
  'Vietnam midnight changes local day within the UTC day') from learning_events where event_id in (pg_temp.u(100),pg_temp.u(102));

insert into vocabulary_state (learner_id,entry_key,level,review_stage,last_outcome,next_review_date,review_count,lapse_count,policy_version,revision)
  values (pg_temp.u(1),'bank|noun|river',0,0,'not_assessed','2026-11-30',0,0,'srs-v1-draft',1);
select pg_temp.reject($q$update vocabulary_state set level = 4$q$,'23514','invalid mastery level');
select pg_temp.reject($q$update vocabulary_state set review_stage = 6$q$,'23514','invalid review stage');

select pg_temp.event(103,'ATTEMPT_RECORDED',
  '{"attempt_id":"00000000-0000-4000-8000-000000000040","skill":"reading","scope":"SYNTH-P1","attempt_type":"unseen",
    "evidence_medium":"text","assessment_status":"qualitative","items":[]}',3);
insert into practice_attempts (learner_id,attempt_id,event_id,session_id,source_ref_id,skill,scope,attempt_type,
  local_date,assessment_status) values (pg_temp.u(1),pg_temp.u(40),pg_temp.u(103),pg_temp.u(10),pg_temp.u(20),
  'reading','SYNTH-P1','unseen','2026-11-29','qualitative');
select pg_temp.reject($q$update practice_attempts set correct = 1,total = 1$q$,'23514','qualitative attempt excluded from verified totals');
select pg_temp.reject($q$insert into attempt_items (learner_id,attempt_id,item_id,outcome,verification)
  values (pg_temp.u(1),pg_temp.u(40),'SYNTH-Q1','correct','provisional')$q$,'23514','provisional answer excluded from graded items');
insert into attempt_items (learner_id,attempt_id,item_id,verification)
  values (pg_temp.u(1),pg_temp.u(40),'SYNTH-Q1','provisional');

insert into error_groups (learner_id,group_id,error_signature,signature_version,skill,category,status)
  values (pg_temp.u(1),pg_temp.u(50),'reading:scope','v1','reading','scope','open');
select pg_temp.event(104,'ERROR_OBSERVED',
  '{"error_id":"00000000-0000-4000-8000-000000000051","group_id":"00000000-0000-4000-8000-000000000050",
    "error_signature":"reading:scope","signature_version":"v1","skill":"reading","category":"scope","observed_evidence":"Synthetic mismatch"}',4);
select pg_temp.event(105,'ERROR_OBSERVED',
  '{"error_id":"00000000-0000-4000-8000-000000000052","group_id":"00000000-0000-4000-8000-000000000050",
    "error_signature":"reading:scope","signature_version":"v1","skill":"reading","category":"scope","observed_evidence":"Synthetic mismatch again"}',5);
insert into error_occurrences (learner_id,error_id,event_id,group_id,session_id,attempt_id,attempt_item_id,
                               local_date,observed_evidence,suspected_cause)
  values (pg_temp.u(1),pg_temp.u(51),pg_temp.u(104),pg_temp.u(50),pg_temp.u(10),pg_temp.u(40),'SYNTH-Q1',
           '2026-11-29','Synthetic mismatch','Unverified hypothesis'),
         (pg_temp.u(1),pg_temp.u(52),pg_temp.u(105),pg_temp.u(50),pg_temp.u(10),null,null,
           '2026-11-29','Synthetic mismatch again',null);
select pg_temp.must(count(*) = 2 and count(distinct group_id) = 1 and count(verified_cause) = 0,
  'repeated occurrences and unverified root cause') from error_occurrences;
select pg_temp.reject($q$update error_occurrences set verified_cause = 'Claim without evidence'$q$,
  '23514','verified cause requires separate evidence');
select pg_temp.reject($q$update error_occurrences set attempt_id = pg_temp.u(999) where attempt_id is not null$q$,
  '23503','unknown attempt FK');
select pg_temp.reject($q$update error_occurrences set session_id = pg_temp.u(11) where attempt_id is not null$q$,
  '23503','attempt and occurrence session mismatch');
select pg_temp.reject($q$update error_occurrences set attempt_item_id = 'SYNTH-MISSING' where attempt_id is not null$q$,
  '23503','unknown attempt item FK');

insert into track_state values (pg_temp.u(1),'PRIMARY_CORE','IVU-60-U001',null,1),
                               (pg_temp.u(1),'IVU-60','IVU-60-U001',null,1);
update track_state set current_unit_key = 'IVU-60-U002' where track_id = 'PRIMARY_CORE';
select pg_temp.must(current_unit_key = 'IVU-60-U001','same unit in independent tracks') from track_state where track_id = 'IVU-60';
select pg_temp.reject($q$insert into unit_progress (learner_id,track_id,unit_key,event_id,status)
  values (pg_temp.u(1),'PRIMARY_CORE','IVU-60-U001',pg_temp.u(105),'completed')$q$,
  '23514','unit completion requires evidence identifiers');

insert into import_batches (learner_id,import_id,source_fingerprint,source_kind,manifest,status)
  values (pg_temp.u(1),pg_temp.u(60),sha256(convert_to('synthetic import','UTF8')),'local','{}','previewed');
select pg_temp.reject($q$insert into import_batches (learner_id,import_id,source_fingerprint,source_kind,manifest,status)
  values (pg_temp.u(1),pg_temp.u(61),sha256(convert_to('synthetic import','UTF8')),'local','{}','previewed')$q$,
  '23505','owner import fingerprint deduplicated');
insert into learning_items (learner_id,entry_key,expression,normalized_expression,normalization_version,pos,sense_key,kind,import_id)
  values (pg_temp.u(1),'run|verb|operate','run','run','v1','verb','operate','vocabulary',pg_temp.u(60));
insert into vocabulary_state (learner_id,entry_key,policy_version,revision)
  values (pg_temp.u(1),'run|verb|operate','srs-v1-draft',7);
select pg_temp.event(106,'LEGACY_BASELINE_IMPORTED',
  '{"record_kind":"item","record_locator":"vocabulary:1","record_hash":"ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff",
   "snapshot":{"entry_key":"run|verb|operate","expression":"run","normalized_expression":"run","normalization_version":"v1",
    "pos":"verb","sense_key":"operate","kind":"vocabulary","srs":{"level":null,"review_count":null}}}',
  6,session_number => null, source_number => null, recorded => null, day => null, imported => pg_temp.u(60));
select pg_temp.must(v.review_count is null and v.last_review_date is null and i.first_studied_date is null
  and v.level is null and v.next_review_date is null, 'legacy unknowns preserved')
  from vocabulary_state v join learning_items i using (learner_id,entry_key) where entry_key = 'run|verb|operate';

select pg_temp.event(107,'SESSION_RESUMED','{}',7,recorded => '2026-11-29 00:01+00');
select pg_temp.must(count(distinct local_date)=1 and count(distinct (observed_at at time zone 'UTC')::date)=2,
  'UTC midnight preserves Vietnam local day') from learning_events where event_id in (pg_temp.u(100),pg_temp.u(107));

set local role anon;
select pg_temp.reject('select * from learner_private.learner_profiles','42501','anonymous access denied');
reset role;
set local role authenticated;
select pg_temp.reject('select * from learner_private.learner_profiles','42501','authenticated direct table read denied');
select pg_temp.reject($q$select * from learner_private.get_event_receipt(pg_temp.u(100))$q$,
  '42501','authenticated private function denied');
select pg_temp.reject('create table learner_private.forbidden (id int)','42501','authenticated private DDL denied');
reset role;

set local role service_role;
select pg_temp.reject('select * from learner_private.learner_profiles','42501','bypass role without schema grants denied');
reset role;

set local role ielts_learner_worker;
select pg_temp.must(count(*) = 0,'worker with no identity sees no profiles') from learner_private.learner_profiles;
select set_config('request.jwt.claim.sub',pg_temp.u(1)::text,true);
select pg_temp.must(count(*) = 1 and bool_and(learner_id = pg_temp.u(1)), 'worker owner policy')
  from learner_private.learner_profiles;
select pg_temp.must(count(*) = 1 and min(committed_revision) = 1, 'owner receipt lookup')
  from learner_private.get_event_receipt(pg_temp.u(100));
select pg_temp.reject('select * from learner_private.import_batches','42501','worker cannot read import manifests');
select pg_temp.reject('delete from learner_private.learning_events','42501','worker cannot delete ledger');
select pg_temp.reject('update learner_private.learning_events set expected_revision = 0','42501','worker cannot rewrite ledger');
select pg_temp.reject($q$insert into learner_private.submission_batches (learner_id,batch_id,event_count)
  values (pg_temp.u(2),pg_temp.u(88),1)$q$,'42501','worker cross-owner write blocked by RLS');
select set_config('request.jwt.claim.sub',pg_temp.u(2)::text,true);
select pg_temp.must(count(*) = 0,'other owner cannot obtain receipt')
  from learner_private.get_event_receipt(pg_temp.u(100));
reset role;
