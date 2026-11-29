-- Operator-only load after canonical tests. This represents storage and query load,
-- with reducer-derived reviews, but bulk batch documents are not replay inputs.
do $$
begin
  if current_database() <> 'postgres' or not exists (
    select from ielts_p03_private.synthetic_deployment where issuer = 'http://p03-synthetic.invalid/auth'
  ) or not exists (select from ielts_p05_private.installation) then
    raise exception 'disposable P05 lab required';
  end if;
end
$$;
set local search_path = pg_catalog, pg_temp;
set local timezone = 'UTC';
set constraints all deferred;
create temp table seed_owners on commit drop as
select p.learner_id, p.revision baseline, p.timezone zone,
  case when u.email = 'p02-a@example.invalid' then 2000 else 4 end slots,
  (u.email = 'p02-a@example.invalid') large_owner,
  md5('p05/scale/source')::uuid source_id
from learner_private.learner_profiles p join auth.users u on u.id = p.learner_id
where u.email in ('p02-a@example.invalid','p02-b@example.invalid');

insert into learner_private.source_refs
  (learner_id,source_ref_id,ref_kind,user_material_id,verification,evidence_locator)
select learner_id,source_id,'user_material','P05-SCALE-FIXTURE','unverified','synthetic/scale'
from seed_owners;

create temp table seed_sessions on commit drop as
select o.*, n, md5('p05/scale/session/' || n)::uuid session_id,
  date '2024-01-01' + (n * 31 % 360) as day
from seed_owners o cross join lateral generate_series(1,o.slots) n;
alter table seed_sessions add primary key (learner_id,n);

insert into learner_private.study_sessions
  (learner_id,session_id,opened_at,local_date,timezone,skill,activity_type,source_ref_id,
    status,closed_at,duration_seconds,current_item,next_action,revision)
select learner_id,session_id,(day + time '08:00') at time zone zone,day,zone,'mixed',
  case n % 3 when 0 then 'recall' when 1 then 'lesson' else 'reading' end,source_id,
  case n % 4 when 0 then 'closed' when 1 then 'paused' else 'active' end,
  case when n % 4 = 0 then (day + 65 + time '09:00') at time zone zone end,
  case when n % 8 = 0 then 46 + n % 121 end,
  case when n % 3 = 1 then 'P05-UNFINISHED' end,
  case when n % 3 = 1 then 'Synthetic next action' end,baseline + 1
from seed_sessions;

create temp table seed_items on commit drop as
select s.*, slot,
  expression || '|' || pos || '|s' || sense entry_key, expression, pos, 's' || sense sense_key,
  md5('p05/scale/intro/' || slot)::uuid intro_id,
  case slot % 4 when 0 then 4 when 1 then 6 else 5 end attempts
from seed_sessions s cross join generate_series(1,10) j
cross join lateral (select (s.n - 1) * 10 + j slot) idx
cross join lateral (select 'scale word ' || ((slot - 1) / 4) expression,
  case slot % 2 when 0 then 'noun' else 'verb' end pos, (slot - 1) / 2 % 2 sense) lex;
alter table seed_items add primary key (learner_id,slot);
insert into learner_private.learning_items
  (learner_id,entry_key,expression,normalized_expression,normalization_version,pos,sense_key,kind,first_studied_date,first_session_id)
select learner_id,entry_key,expression,expression,'lexical-nfkc-casefold-u15-v1',pos,sense_key,'vocabulary',day,session_id
from seed_items;

-- Every item gets 4, 5 or 6 distinct actual synthetic assessments.
-- Resolve stage, interval, date membership and failures with the committed P04 reducer.
create temp table seed_reviews on commit drop as
with recursive histories as (
  select i.learner_id,i.slot,0 step, i.day local_date, reducer.state,
    null::learner_private.outcome outcome, reducer.timing, reducer.counted_review, reducer.counted_lapse,
    null::learner_private.vocabulary_state prior
  from seed_items i
  cross join lateral ielts_p03_private.p04_reduce(
    row(i.learner_id,i.entry_key,null,null,null,null,null,null,null,null,
      'learning-policy-v1',1)::learner_private.vocabulary_state,
    'not_assessed',i.day,false,false,1) reducer
  union all
  select i.learner_id,i.slot,h.step+1,d.day,reducer.state,obs.outcome,reducer.timing,
    reducer.counted_review,reducer.counted_lapse,h.state
  from histories h join seed_items i using (learner_id,slot)
  cross join lateral (select case when i.slot % 7 = 3 and h.step = 2 then h.local_date
    when h.step = 0 then i.day else (h.state).next_review_date end as day) d
  cross join lateral (select (case when (i.slot % 7 = 3 and h.step between 1 and 2) or ((i.slot % 13 = 9 or not i.large_owner) and h.step = i.attempts - 1) then 'failed'
    when i.slot % 11 = 4 and h.step = 2 then 'assisted'
    when i.slot % 5 = 2 then 'productive' else 'recalled' end)::learner_private.outcome outcome) obs
  cross join lateral ielts_p03_private.p04_reduce(h.state,obs.outcome,d.day,h.step>0,d.day=h.local_date and h.step>0,1) reducer
  where h.step < i.attempts
)
select *,md5('p05/scale/review/' || slot || '/' || step)::uuid event_id from histories where step > 0;
alter table seed_reviews add primary key (learner_id,slot,step);

create temp table seed_ledger (
  learner_id uuid not null, event_id uuid not null, observed_at timestamptz not null,
  day date not null, zone text not null, kind learner_private.event_kind not null,
  session_id uuid not null, source_id uuid, policy text not null, payload jsonb not null
) on commit drop;
insert into seed_ledger
select i.learner_id,i.intro_id,(i.day + time '08:01') at time zone i.zone,i.day,i.zone,
  'ITEM_INTRODUCED'::learner_private.event_kind,i.session_id,i.source_id,'learning-policy-v1',
  jsonb_build_object('entry_key',i.entry_key,'expression',i.expression,'normalized_expression',i.expression,
    'normalization_version','lexical-nfkc-casefold-u15-v1','pos',i.pos,'sense_key',i.sense_key,
    'kind','vocabulary','schedule_requested',true)
from seed_items i
union all
select i.learner_id,r.event_id,(r.local_date + time '11:00' + r.step * interval '1 minute') at time zone i.zone,
  r.local_date,i.zone,'ITEM_ASSESSED',i.session_id,i.source_id,'learning-policy-v1',
  jsonb_build_object('entry_key',i.entry_key,'assessment_kind',case when r.step = 1 then 'first_assessment' else 'review' end,
    'outcome',r.outcome,'assistance',case when r.outcome = 'assisted' then 'hint' else 'none' end,
    'new_context',r.outcome = 'productive','evidence','Synthetic observed response ' || repeat('x',r.slot % 116))
from seed_reviews r join seed_items i using (learner_id,slot)
union all
select learner_id,md5('p05/scale/open/' || n)::uuid,(day + time '08:00') at time zone zone,day,zone,
  'SESSION_OPENED',session_id,source_id,'p03-synthetic-v1',
  jsonb_build_object('skill','mixed','activity_type','lesson','environment','local')
from seed_sessions
union all
select learner_id,md5('p05/scale/close/' || n)::uuid,(day + 65 + time '09:00') at time zone zone,day + 65,zone,
  'SESSION_CLOSED',session_id,null,'p03-synthetic-v1',jsonb_build_object('current_item',null,'duration_seconds',case when n % 8 = 0 then 46 + n % 121 end)
from seed_sessions where n % 4 = 0
union all
select learner_id,md5('p05/scale/pause/' || n)::uuid,(day + 65 + time '09:00') at time zone zone,day + 65,zone,
  'SESSION_PAUSED',session_id,null,'p03-synthetic-v1',
  jsonb_build_object('current_item',case when n % 3 = 1 then 'P05-UNFINISHED' end)
from seed_sessions where n % 4 = 1
union all
select i.learner_id,md5('p05/scale/encounter/' || i.slot)::uuid,
  (s.day + time '09:00') at time zone i.zone,s.day,i.zone,'ITEM_REENCOUNTERED',
  s.session_id,i.source_id,'learning-policy-v1',
  jsonb_build_object('entry_key',i.entry_key,'evidence_type','review')
from seed_items i join seed_sessions s on s.learner_id = i.learner_id and s.n = i.n
where i.slot % 12 = 0;

create temp table seed_errors on commit drop as
select s.*, j, md5('p05/scale/error-group/' || (n % 81) || '/' || (j % 2))::uuid group_id,
  md5('p05/scale/occurrence/' || n || '/' || j)::uuid error_id,
  md5('p05/scale/error-event/' || n || '/' || j)::uuid event_id,
  'category-' || (n % 81) || '-' || (j % 2) category
from seed_sessions s cross join generate_series(1,5) j;
insert into learner_private.error_groups
  (learner_id,group_id,error_signature,signature_version,skill,category,status,last_seen,next_action)
select learner_id,group_id,'reading:' || category,'p03-synthetic-category-v1','reading',category,'open',max(day),
  'Synthetic remedy ' || repeat('a',256) from seed_errors group by learner_id,group_id,category;
insert into seed_ledger
select learner_id,event_id,(day + time '09:20' + j * interval '1 minute') at time zone zone,day,zone,
  'ERROR_OBSERVED',session_id,source_id,'p03-synthetic-v1',jsonb_build_object('error_id',error_id,'group_id',group_id,
    'skill','reading','category',category,'error_signature','reading:' || category,
    'signature_version','p03-synthetic-category-v1','observed_evidence','Synthetic mismatch ' || repeat('x',n % 150))
from seed_errors;

create temp table seed_attempts on commit drop as
select s.*, j, md5('p05/scale/attempt/' || n || '/' || j)::uuid attempt_id,
  md5('p05/scale/attempt-event/' || n || '/' || j)::uuid event_id
from seed_sessions s cross join generate_series(1,2) j;
insert into seed_ledger
select learner_id,event_id,(day + time '09:40' + j * interval '1 minute') at time zone zone,day,zone,
  'ATTEMPT_RECORDED',session_id,source_id,'p03-synthetic-v1',jsonb_build_object(
    'attempt_id',attempt_id,'skill','reading','scope','P05-SCALE','attempt_type',case j when 1 then 'unseen' else 'repeat' end,
    'evidence_medium','text','assessment_status','qualitative',
    'items',jsonb_build_array(jsonb_build_object('item_id','Q1','response_excerpt','Synthetic response',
      'verification','provisional','outcome','observed')))
from seed_attempts;

create temp table seed_ordered on commit drop as
select e.*, row_number() over (partition by e.learner_id order by observed_at,event_id) n, o.baseline
from seed_ledger e join seed_owners o using (learner_id);
alter table seed_ordered add primary key (learner_id,event_id);
create temp table seed_documents on commit drop as
select e.*, md5('p05/scale/batch/' || ((n - 1) / 100))::uuid batch_id,
  ((n - 1) % 100 + 1)::smallint batch_position,
  extract(epoch from ((observed_at at time zone zone) - (observed_at at time zone 'UTC')))::integer utc_offset,
  jsonb_build_object('event_id',event_id,'event_type',kind,'contract_version',1,'policy_version',policy,
    'expected_revision',baseline+n-1,'observed_at',observed_at,'local_date',day,'timezone',zone,
    'session_id',session_id,'source_ref_id',source_id,'payload',payload) doc
from seed_ordered e;

insert into learner_private.submission_batches
  (learner_id,batch_id,event_count,received_at,p03_request_events)
select learner_id,batch_id,count(*)::smallint,timestamptz '2025-06-01 00:00+00',
  jsonb_agg(doc order by batch_position) from seed_documents group by learner_id,batch_id;
insert into learner_private.learning_events
  (learner_id,event_id,batch_id,batch_position,event_type,contract_version,policy_version,observed_at,local_date,
   timezone,utc_offset_seconds,received_at,session_id,source_ref_id,consent_basis,consent_version,expected_revision,
   committed_revision,commit_sequence,payload,payload_hash)
select learner_id,event_id,batch_id,batch_position,kind,1,policy,observed_at,day,zone,utc_offset,
  timestamptz '2025-06-01 00:00+00',session_id,source_id,'explicit',0,baseline+n-1,baseline+n,baseline+n,
  payload,sha256(convert_to(payload::text,'UTF8')) from seed_documents;

insert into learner_private.item_sources (learner_id,entry_key,source_ref_id,event_id,evidence_type)
select learner_id,entry_key,source_id,intro_id,'introduced' from seed_items;
insert into learner_private.review_history
  (learner_id,event_id,entry_key,local_date,assessment_kind,timing,outcome,previous_level,new_level,
   previous_stage,new_stage,previous_due,new_due,counted_review,counted_lapse)
select learner_id,event_id,(state).entry_key,local_date,case when step=1 then 'first_assessment' else 'review' end,
  timing,outcome,(prior).level,(state).level,(prior).review_stage,(state).review_stage,
  (prior).next_review_date,(state).next_review_date,counted_review,counted_lapse from seed_reviews;

insert into ielts_p04_private.p04_observations
select i.learner_id,md5('p05/scale/observation/' || e.event_id)::uuid,e.event_id,i.intro_id,
  e.doc || jsonb_build_object('utc_offset_seconds',e.utc_offset),true,true,
  coalesce(e.payload->>'assistance' = 'none',false),(e.payload->>'outcome')::learner_private.outcome,
  coalesce((e.payload->>'new_context')::boolean,false)
from seed_documents e join seed_items i on i.learner_id=e.learner_id and i.entry_key=e.payload->>'entry_key'
where e.kind in ('ITEM_INTRODUCED','ITEM_ASSESSED');
insert into learner_private.vocabulary_state
select (r.state).learner_id,(r.state).entry_key,(r.state).level,(r.state).review_stage,(r.state).last_outcome,
  (r.state).last_review_date,(r.state).next_review_date,(r.state).review_count,(r.state).lapse_count,
  (r.state).last_advanced_date,(r.state).policy_version,e.baseline+e.n
from seed_reviews r join seed_items i using (learner_id,slot) join seed_ordered e using (learner_id,event_id)
where r.step = i.attempts;
insert into learner_private.error_occurrences
  (learner_id,error_id,event_id,group_id,session_id,local_date,observed_evidence,suspected_cause,correction_procedure)
select learner_id,error_id,event_id,group_id,session_id,day,'Synthetic mismatch','Synthetic hypothesis',
  repeat('synthetic procedure ',48) from seed_errors;
insert into learner_private.practice_attempts
  (learner_id,attempt_id,event_id,session_id,source_ref_id,skill,scope,attempt_type,observed_at,local_date,
    duration_seconds,evidence_medium,assessment_status,assessment_limits)
select a.learner_id,a.attempt_id,a.event_id,a.session_id,a.source_id,'reading','P05-SCALE',
  case a.j when 1 then 'unseen' else 'repeat' end,e.observed_at,a.day,
  case when a.n % 3 = 0 then 20+a.n%70 end,'text','qualitative','Synthetic, grading unavailable'
from seed_attempts a join seed_ordered e using (learner_id,event_id);
insert into learner_private.attempt_items (learner_id,attempt_id,item_id,response_excerpt,outcome,verification)
select learner_id,attempt_id,'Q1','Synthetic excerpt','observed','provisional' from seed_attempts;

update learner_private.study_sessions s set revision = e.baseline + e.n
from (select distinct on (learner_id,session_id) learner_id,session_id,baseline,n
  from seed_ordered where kind in ('SESSION_OPENED','SESSION_PAUSED','SESSION_CLOSED')
  order by learner_id,session_id,n desc) e
where (s.learner_id,s.session_id) = (e.learner_id,e.session_id);
update learner_private.learner_profiles p set revision = e.final_revision
from (select learner_id,max(baseline+n) final_revision from seed_ordered group by learner_id) e
where e.learner_id=p.learner_id;

set constraints all immediate;
do $$
begin
  if (select count(*) from seed_items where large_owner) <> 20000
     or (select count(*) from seed_reviews r join seed_owners o using (learner_id) where large_owner) <> 100000
     or (select count(*) from seed_errors where large_owner) <> 10000
     or (select count(*) from seed_sessions where large_owner) <> 2000
     or (select count(*) from seed_owners) <> 2 then
    raise exception 'unexpected scale cardinalities';
  end if;
  if (select count(distinct v.review_stage)
      from learner_private.vocabulary_state v join seed_items i using (learner_id,entry_key) where i.large_owner) <> 6
     or not exists (select from seed_reviews where timing = 'same_day' and outcome = 'failed' and not counted_review)
     or not exists (select from seed_items group by entry_key having count(distinct learner_id) = 2)
     or not exists (select from seed_sessions group by learner_id,day having count(*) > 1) then
    raise exception 'expected scale diversity absent';
  end if;
  if exists (
    select from seed_items i join learner_private.vocabulary_state v using (learner_id,entry_key)
    cross join lateral (select count(*) filter (where r.counted_review) reviews,
      count(*) filter (where r.counted_lapse) lapses,max(r.local_date) last_day
      from seed_reviews r where r.learner_id=i.learner_id and r.slot=i.slot) h
    where (v.review_count,v.lapse_count,v.last_review_date) is distinct from (h.reviews,h.lapses,h.last_day)
  ) or exists (
    select from seed_documents d join learner_private.learning_events e using (learner_id,event_id)
    where (e.commit_sequence,e.local_date,e.event_type) is distinct from (d.baseline+d.n,d.day,d.kind)
  ) or exists (
    select from seed_reviews r join learner_private.review_history h using (learner_id,event_id)
    join learner_private.learning_events e using (learner_id,event_id)
    where (h.entry_key,h.outcome,h.local_date) is distinct from
      (e.entry_key,(e.payload->>'outcome')::learner_private.outcome,e.local_date)
  ) then raise exception 'scale linkage or counter invariant failed'; end if;
end
$$;
select case when o.large_owner then 'A' else 'B' end owner,
  (select count(*) from seed_sessions s where s.learner_id=o.learner_id) sessions,
  (select count(*) from seed_items i where i.learner_id=o.learner_id) items,
  (select count(*) from seed_reviews r where r.learner_id=o.learner_id) reviews,
  (select count(*) from seed_errors e where e.learner_id=o.learner_id) error_occurrences,
  (select count(*) from seed_attempts a where a.learner_id=o.learner_id) attempts,
  (select count(*) from seed_documents d where d.learner_id=o.learner_id) events
from seed_owners o order by owner;
