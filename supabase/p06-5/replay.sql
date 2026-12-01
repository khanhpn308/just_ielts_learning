\set ON_ERROR_STOP on
-- Apply only to the disposable P06.5 clone. A mismatch rolls back the rebuild.
begin isolation level repeatable read;
set local timezone = 'UTC';
set local datestyle = 'ISO, YMD';
set local search_path = pg_catalog;
do $$
begin
  if current_database() <> 'p065_recovery'
     or not exists (select from ielts_p03_private.synthetic_deployment
       where issuer = 'http://p03-synthetic.invalid/auth') then
    raise exception 'replay requires the isolated P06.5 recovery database';
  end if;
end
$$;

create temp table replay_manifest (relation text primary key, projection_count bigint, sha256 text);
create function pg_temp.manifest()
returns table (relation text, projection_count bigint, sha256 text)
language plpgsql as $$
begin
  foreach relation in array array['learner_profiles','track_state','study_sessions','learning_items',
     'item_sources','practice_attempts','attempt_items','error_groups','error_occurrences','unit_progress',
     'topic_progress','source_refs','learning_events','submission_batches','vocabulary_state','review_history']
  loop
    return query execute format(
      'select $1, count(*), encode(sha256(convert_to(coalesce(string_agg(j::text, E''\n'' order by j::text collate "C"), ''''), ''UTF8'')), ''hex'')
       from (select to_jsonb(t) as j from learner_private.%I t) rows', relation)
      using relation;
  end loop;
end
$$;
insert into replay_manifest select * from pg_temp.manifest();

do $$
begin
  if exists (select from learner_private.import_batches)
     or exists (select from learner_private.error_retests)
     or exists (select from learner_private.vocabulary_state v
       where v.policy_version <> 'learning-policy-v1' or v.next_review_date is null
         or v.level is null or v.review_stage is null or v.last_outcome is null
         or v.review_count is null or v.lapse_count is null)
     or exists (select from learner_private.learning_events l
       where (l.policy_version not in ('p03-synthetic-v1','learning-policy-v1','session-lifecycle-v1')
           or (l.policy_version = 'session-lifecycle-v1' and l.event_type not in ('SESSION_OPENED','SESSION_PAUSED','SESSION_CLOSED'))) or l.consent_basis not in ('explicit','standing')) then
    raise exception 'unsupported history or projection in P06.5 replay';
  end if;
  if exists (
    select from learner_private.learner_profiles p
    left join learner_private.learning_events l using (learner_id)
    group by p.learner_id, p.revision
    having count(l.event_id) <> p.revision or (p.revision > 0 and
      (min(l.commit_sequence) <> 1 or max(l.commit_sequence) <> p.revision
       or count(distinct l.commit_sequence) <> p.revision))
  ) then
    raise exception 'revision or sequence mismatch';
  end if;
  if exists (
    select from learner_private.submission_batches b
    left join learner_private.learning_events l using (learner_id,batch_id)
    group by b.learner_id,b.batch_id,b.event_count,b.p03_request_events
    having b.p03_request_events is null or count(l.event_id) <> b.event_count
      or min(l.batch_position) <> 1 or max(l.batch_position) <> b.event_count
      or count(distinct l.batch_position) <> b.event_count
      or count(distinct l.policy_version) <> 1
      or min(l.commit_sequence - l.batch_position) <> max(l.commit_sequence - l.batch_position)
  ) then
    raise exception 'incomplete or unordered committed batch';
  end if;
end
$$;

do $$
declare
  plan record;
  prefix jsonb;
begin
  for plan in select m.*,g.manifest,g.manifest_digest,g.scope,g.action,g.confirmation,g.issued_at,g.expires_at
    from ielts_p065_private.manifests m join ielts_p064_private.grants g
      on (g.learner_id,g.grant_id) = (m.learner_id,m.manifest_id)
  loop
    if ielts_p064_private.digest_v1(plan.manifest) is distinct from plan.manifest_digest
       or plan.confirmation->>'proposal_digest' is distinct from plan.manifest_digest
       or plan.confirmation->>'decision' is distinct from 'approved'
       or plan.manifest->>'owner_id' is distinct from plan.learner_id::text
       or plan.manifest->>'session_id' is distinct from plan.session_id::text
       or plan.manifest->>'action_id' is distinct from plan.action->>'id'
       or plan.manifest->>'installation_id' is distinct from plan.scope->>'installation_id'
       or (plan.manifest->>'consent_basis' = 'standing' and not exists (
         select from ielts_p064_private.consent c where c.learner_id = plan.learner_id
           and c.version = (plan.manifest->>'consent_version')::bigint and c.enabled
           and c.recorded_at <= plan.issued_at
       )) then
      raise exception 'invalid manifest authorization provenance';
    end if;
    prefix := ielts_p065_private.verify_progress(plan.learner_id,plan.manifest_id,plan.manifest);
    if prefix is null or ielts_p065_private.previous_progress(plan.learner_id,plan.session_id,plan.previous_manifest_id) is null
    then raise exception 'invalid operational receipt progress'; end if;
  end loop;
  if exists (
    select from ielts_p065_private.activity_fences f
    join ielts_p064_private.grants g on (g.learner_id,g.grant_id) = (f.learner_id,f.manifest_id)
    join ielts_p065_private.manifests m on (m.learner_id,m.manifest_id) = (f.learner_id,f.manifest_id)
    where g.manifest->>'mode' <> 'session_end'
       or (f.reconciled_at is null and (
         select count(*) from ielts_p065_private.progress p
         where (p.learner_id,p.manifest_id) = (f.learner_id,f.manifest_id)
       ) >= jsonb_array_length(g.manifest->'batches'))
  ) then raise exception 'open activity fence on non-pending or completed closure manifest'; end if;
  if exists (
    select from ielts_p065_private.activity_dispositions d
    where ielts_p064_private.digest_v1(d.proposal) is distinct from d.proposal_digest
       or d.confirmation->>'proposal_digest' is distinct from d.proposal_digest
       or d.confirmation->>'decision' is distinct from 'approved'
       or d.proposal->>'owner_id' is distinct from d.learner_id::text
       or d.proposal->>'installation_id' is distinct from d.installation_id::text
       or d.proposal->>'session_id' is distinct from d.session_id::text
       or d.proposal->>'auth_session_id' is distinct from d.auth_session_id::text
       or d.proposal->>'action_id' is distinct from d.action_id::text
  ) then raise exception 'invalid qualified disposition provenance'; end if;
  if exists (
    select from ielts_p065_private.session_activities a
    where a.state = 'QUALIFIED_DEFERRED' and not exists (
      select from ielts_p065_private.activity_dispositions d
      where (d.learner_id,d.installation_id,d.session_id,d.disposition_id) =
            (a.learner_id,a.installation_id,a.session_id,a.disposition_id)
        and d.disposition = 'defer'
        and a.activity_id = any(d.affected_activity_ids)
        and (d.proposal->'activity_ids') ? a.activity_id::text
        and a.disposition_reason is not distinct from d.reason
    )
  ) then raise exception 'deferred activity lacks qualified disposition provenance'; end if;
  if exists (
    select from ielts_p065_private.session_activities a
    join learner_private.study_sessions s on (s.learner_id,s.session_id) = (a.learner_id,a.session_id)
    where s.status = 'closed' and a.state not in ('ACCOUNTED','QUALIFIED_DEFERRED','REJECTED')
  ) then raise exception 'closed session has unresolved session activity'; end if;
  if exists (
    select from learner_private.learning_events e
    where e.policy_version = 'session-lifecycle-v1' and not exists (
      select from ielts_p065_private.progress p
      join ielts_p064_private.grants g on (g.learner_id,g.grant_id) = (p.learner_id,p.manifest_id)
      where (p.learner_id,p.batch_id) = (e.learner_id,e.batch_id)
        and (g.manifest->'required_event_ids') ? e.event_id::text
    )
  ) then raise exception 'unbound lifecycle event'; end if;
  if exists (
    select from learner_private.learning_events e
    where e.consent_basis = 'standing' and not exists (
      select from ielts_p065_private.progress p
      join ielts_p064_private.grants g on (g.learner_id,g.grant_id) = (p.learner_id,p.manifest_id)
      where (p.learner_id,p.batch_id) = (e.learner_id,e.batch_id) and g.manifest->>'consent_basis' = 'standing'
    )
  ) then raise exception 'unbound standing-consent event'; end if;
  if exists (
    select from ielts_p065_private.progress p
    join ielts_p064_private.grants g on (g.learner_id,g.grant_id) = (p.learner_id,p.manifest_id)
    join learner_private.learning_events e on (e.learner_id,e.batch_id) = (p.learner_id,p.batch_id)
    join learner_private.submission_batches b on (b.learner_id,b.batch_id) = (p.learner_id,p.batch_id)
    cross join lateral (select g.manifest->'evidence'->(e.expected_revision -
      (g.manifest->>'initial_owner_revision')::bigint)::integer as ref,
      b.p03_request_events->(e.batch_position-1) as doc) r
    where e.policy_version = 'learning-policy-v1' and e.event_type <> 'ERROR_OBSERVED' and not exists (
      select from ielts_p063_private.attestations a
      join ielts_p04_private.p04_observations v on (v.learner_id,v.event_id) = (a.owner_id,a.event_id)
      where (a.owner_id,a.event_id,a.session_id) = (e.learner_id,e.event_id,e.session_id)
        and a.installation_id::text = g.scope->>'installation_id'
        and a.observation_id::text = r.ref->>'id'
        and a.event_digest = r.ref->>'event_digest' and a.evidence_digest = r.ref->>'evidence_digest'
        and a.event_digest = encode(sha256(convert_to(r.doc::text,'UTF8')),'hex')
        and a.evidence_digest = encode(sha256(convert_to(a.record::text,'UTF8')),'hex')
        and (a.record->'event')::text = r.doc::text and v.event_document::text = r.doc::text
        and v.observation_id = a.observation_id
        and v.introduction_event_id::text = a.record->>'introduction_event_id'
        and v.scheduled_eligible = (a.record->>'eligible')::boolean
        and v.actual_response = (e.event_type = 'ITEM_ASSESSED')
        and v.independent = coalesce(e.event_type = 'ITEM_ASSESSED' and
          a.record #>> '{observation,mode}' = 'independent',false)
        and v.verified_outcome::text is not distinct from
          case when e.event_type = 'ITEM_ASSESSED' then r.doc #>> '{payload,outcome}' end
        and not v.verified_new_context
    )
  ) then raise exception 'invalid P06.3 projector evidence'; end if;
  if exists (
    select from ielts_p065_private.progress p
    join ielts_p064_private.grants g on (g.learner_id,g.grant_id) = (p.learner_id,p.manifest_id)
    join learner_private.learning_events e on (e.learner_id,e.batch_id) = (p.learner_id,p.batch_id)
    join learner_private.submission_batches b on (b.learner_id,b.batch_id) = (p.learner_id,p.batch_id)
    cross join lateral (select g.manifest->'evidence'->(e.expected_revision -
      (g.manifest->>'initial_owner_revision')::bigint)::integer as ref,
      b.p03_request_events->(e.batch_position-1) as doc) r
    where e.event_type = 'ERROR_OBSERVED' and not exists (
      select from ielts_p063_private.attestations a
      where (a.owner_id,a.event_id,a.session_id) = (e.learner_id,e.event_id,e.session_id)
        and a.installation_id::text = g.scope->>'installation_id'
        and a.record->>'scope' = 'OBJECTIVE_ERROR_OBSERVED'
        and a.observation_id::text = r.ref->>'id'
        and a.record->>'introduction_event_id' = r.ref->>'depends_on'
        and a.event_digest = r.ref->>'event_digest' and a.evidence_digest = r.ref->>'evidence_digest'
        and a.event_digest = encode(sha256(convert_to(r.doc::text,'UTF8')),'hex')
        and a.evidence_digest = encode(sha256(convert_to(a.record::text,'UTF8')),'hex')
        and (a.record->'event')::text = r.doc::text
    )
  ) then raise exception 'invalid error observation evidence'; end if;
end
$$;

set constraints all deferred;
update learner_private.learner_profiles set active_track = null, revision = 0;
delete from learner_private.error_occurrences;
delete from learner_private.error_groups;
delete from learner_private.attempt_items;
delete from learner_private.practice_attempts;
delete from learner_private.review_history;
delete from learner_private.vocabulary_state;
delete from learner_private.item_sources;
delete from learner_private.learning_items;
delete from learner_private.unit_progress;
delete from learner_private.topic_progress;
delete from learner_private.study_sessions;
delete from learner_private.track_state;

do $$
declare
  e learner_private.learning_events;
  b learner_private.submission_batches;
  expected learner_private.learning_events;
begin
  for e in select * from learner_private.learning_events order by learner_id, commit_sequence
  loop
    select * into strict b from learner_private.submission_batches
      where learner_id = e.learner_id and batch_id = e.batch_id;
    expected := ielts_p03_private.make_event(e.learner_id, e.batch_id, e.batch_position,
      b.p03_request_events->(e.batch_position - 1), b.received_at, e.consent_version);
    expected.consent_basis := e.consent_basis;
    if to_jsonb(e) is distinct from to_jsonb(expected) then
      raise exception 'committed event differs from canonical request';
    end if;
    perform ielts_p03_private.project_versioned(e, b.p03_request_events->(e.batch_position - 1), false);
  end loop;
  update learner_private.learner_profiles p set revision = coalesce((
    select max(l.commit_sequence) from learner_private.learning_events l where l.learner_id = p.learner_id
  ), 0);
end
$$;
set constraints all immediate;
do $$
begin
  if exists (select * from pg_temp.manifest() except select * from replay_manifest)
     or exists (select * from replay_manifest except select * from pg_temp.manifest()) then
    raise exception 'projection counts or hashes differ';
  end if;
end
$$;

select relation, projection_count, sha256 from replay_manifest order by relation;
commit;
