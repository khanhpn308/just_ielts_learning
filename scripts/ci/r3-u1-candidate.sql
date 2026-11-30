-- U1 corrective candidate. Apply only inside a single transaction, during
-- maintenance, after the R3 schema is present. No new privileges or API paths.
-- This candidate is deliberately outside the migration directory until tested.
lock table learner_private.learner_profiles, learner_private.study_sessions,
  ielts_p065_private.session_states, ielts_p065_private.session_activities,
  ielts_p065_private.activity_fences, ielts_p065_private.observed
  in share row exclusive mode;

do $$
begin
  -- Never rewrite a previously closed canonical session or manufacture proof.
  if exists (
    select from ielts_p065_private.session_activities a
    join learner_private.study_sessions s
      on (s.learner_id,s.session_id) = (a.learner_id,a.session_id)
    where a.state = 'QUALIFIED_DEFERRED' and a.disposition_id is null
      and s.status = 'closed'
  ) then
    raise exception using errcode = 'P0565', message = 'U1_CLOSED_HISTORY_REVIEW_REQUIRED';
  end if;
  -- Only repair the specific R3 legacy-fence backfill. Unexpected evidence
  -- or absent metadata requires independent review, not guessed recovery.
  if exists (
    select from ielts_p065_private.session_activities a
    where a.state = 'QUALIFIED_DEFERRED' and a.disposition_id is null
      and (
        a.observation_id is not null or a.event_id is not null
        or a.disposition_reason is not null
        or not exists (
          select from ielts_p065_private.activity_fences f
          where (f.learner_id,f.installation_id,f.session_id,f.action_id) =
                (a.learner_id,a.installation_id,a.session_id,a.action_id)
            and f.reconciled_at is not null and f.kind = a.kind)
        or exists (
          select from ielts_p065_private.observed o
          where (o.learner_id,o.installation_id,o.session_id,o.observation_id) =
                (a.learner_id,a.installation_id,a.session_id,a.action_id))
        or not exists (
          select from ielts_p065_private.session_states s
          where (s.learner_id,s.installation_id,s.session_id) =
                (a.learner_id,a.installation_id,a.session_id))
      )
  ) then
    raise exception using errcode = 'P0565', message = 'U1_LEGACY_PROVENANCE_REVIEW_REQUIRED';
  end if;
end
$$;

with restored as (
  update ielts_p065_private.session_activities a
  set state = case when a.kind in ('submit','introduce','encounter','activity')
      then 'CAPTURE_PENDING' else 'COORDINATED' end,
      updated_at = clock_timestamp()
  where a.state = 'QUALIFIED_DEFERRED' and a.disposition_id is null
  returning learner_id,installation_id,session_id
), affected as (
  select distinct learner_id,installation_id,session_id from restored
)
update ielts_p065_private.session_states s
set activity_revision = s.activity_revision + 1,
    intake_revision = s.intake_revision + 1,
    updated_at = clock_timestamp()
from affected a
where (s.learner_id,s.installation_id,s.session_id) =
      (a.learner_id,a.installation_id,a.session_id);

-- Existing qualified decisions remain untouched. Reapplication is a no-op.
-- Original fences, grants, receipts, observations and canonical rows stay intact.
