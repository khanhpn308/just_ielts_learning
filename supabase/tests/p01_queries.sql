-- P01 query examples for an authorized internal caller. Bind the verified owner.
prepare p01_resume(uuid, int) as
select session_id, skill, track_id, unit_key, status, current_item, next_action, revision
from learner_private.study_sessions
where learner_id = $1 and status in ('active','paused')
order by revision desc, session_id limit $2;

prepare p01_daily_items(uuid, date, date, date, text, int) as
select entry_key, expression, kind, first_studied_date, first_session_id
from learner_private.learning_items
where learner_id = $1 and first_studied_date >= $2 and first_studied_date < $3
  and (first_studied_date, entry_key) > ($4, $5)
order by first_studied_date, entry_key limit $6;

prepare p01_session_items(uuid, uuid, date, text, int) as
select entry_key, expression, kind, first_studied_date
from learner_private.learning_items
where learner_id = $1 and first_session_id = $2 and (first_studied_date, entry_key) > ($3, $4)
order by first_studied_date, entry_key limit $5;

prepare p01_due(uuid, date, date, text, int) as
select entry_key, level, review_stage, next_review_date, revision
from learner_private.vocabulary_state
where learner_id = $1 and next_review_date <= $2 and (next_review_date, entry_key) > ($3, $4)
order by next_review_date, entry_key limit $5;

prepare p01_due_counts(uuid, date) as
select count(*) as due_including_overdue, count(*) filter (where next_review_date < $2) as overdue
from learner_private.vocabulary_state where learner_id = $1 and next_review_date <= $2;

prepare p01_forgotten(uuid, date, date, int) as
select entry_key, count(*) as failed_outcomes, count(distinct local_date) as failed_days
from learner_private.review_history
where learner_id = $1 and local_date >= $2 and local_date < $3 and outcome = 'failed'
group by entry_key order by failed_outcomes desc, entry_key limit $4;

prepare p01_recurring(uuid, date, date, int) as
select g.group_id, g.skill, g.category, count(*) as occurrences, max(o.local_date) as last_seen_in_window
from learner_private.error_occurrences o join learner_private.error_groups g using (learner_id, group_id)
where o.learner_id = $1 and o.local_date >= $2 and o.local_date < $3
group by g.learner_id, g.group_id having count(*) >= 2
order by occurrences desc, g.group_id limit $4;

prepare p01_unresolved(uuid,int) as
select group_id, skill, category, status, last_seen, retest_due, next_action
from learner_private.error_groups where learner_id = $1 and status in ('open','retest_due','unknown')
order by retest_due nulls last, group_id limit $2;

prepare p01_attempts(uuid,learner_private.skill,int) as
select attempt_id, scope, attempt_type, assessment_status, local_date, duration_seconds, correct, total
from learner_private.practice_attempts where learner_id = $1 and skill = $2
order by local_date desc nulls last, attempt_id limit $3;

-- One pre-aggregated bucket. Repeat server-side for a bounded day/week/month series.
prepare p01_summary(uuid,date,date) as
select
  (select count(*) from learner_private.learning_items
    where learner_id = $1 and first_studied_date >= $2 and first_studied_date < $3) as new_items,
  (select count(*) from learner_private.study_sessions
    where learner_id = $1 and local_date >= $2 and local_date < $3) as sessions_opened,
  (select count(*) from learner_private.learning_events
    where learner_id = $1 and local_date >= $2 and local_date < $3 and event_type = 'SESSION_CLOSED') as sessions_closed,
  (select count(*) from learner_private.error_occurrences
    where learner_id = $1 and local_date >= $2 and local_date < $3) as errors_observed,
  (select count(*) from learner_private.error_retests
    where learner_id = $1 and local_date >= $2 and local_date < $3 and result is not null) as error_retests,
  r.assessments, r.reviewed_items, r.counted_reviews, r.vocabulary_retests, a.attempts, a.known_duration_attempts,
  a.known_duration_seconds, a.unseen_verified_correct, a.unseen_verified_total
from lateral (
  select count(*) as assessments, count(distinct entry_key) filter (where assessment_kind = 'review') as reviewed_items,
    count(*) filter (where counted_review) as counted_reviews,
    count(*) filter (where assessment_kind = 'retest') as vocabulary_retests
  from learner_private.review_history where learner_id = $1 and local_date >= $2 and local_date < $3
) r cross join lateral (
  select count(*) as attempts, count(duration_seconds) as known_duration_attempts,
    sum(duration_seconds) as known_duration_seconds,
    sum(correct) filter (where attempt_type = 'unseen' and assessment_status = 'verified') as unseen_verified_correct,
    sum(total) filter (where attempt_type = 'unseen' and assessment_status = 'verified') as unseen_verified_total
  from learner_private.practice_attempts where learner_id = $1 and local_date >= $2 and local_date < $3
) a;
