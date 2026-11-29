-- Each genuine Auth user gets one row in every personal table and two distinct receipt IDs.
set local search_path = learner_private, pg_catalog;
create temp table fixture as
select id, case email when 'p02-a@example.invalid' then 1 else 2 end as slot
from auth.users where email in ('p02-a@example.invalid','p02-b@example.invalid');

create function pg_temp.key(n integer) returns uuid language sql immutable as $$
  select ('00000000-0000-4000-8000-' || lpad(n::text, 12, '0'))::uuid
$$;

do $$begin
  if (select count(*) from fixture) <> 2 then raise exception 'expected two Auth users'; end if;
end$$;

insert into learner_profiles (learner_id, timezone, target_band, revision)
select id, case slot when 1 then 'Asia/Ho_Chi_Minh' else 'Pacific/Auckland' end, 7 + slot * 0.5, 1 from fixture;
insert into track_state (learner_id, track_id, revision) select id, 'SYNTH', 1 from fixture;
insert into source_refs (learner_id, source_ref_id, ref_kind, user_material_id, verification)
select id, pg_temp.key(20), 'user_material', 'P02-PRIVATE-PAYLOAD-CANARY', 'unverified' from fixture;
insert into import_batches (learner_id, import_id, source_fingerprint, source_kind, manifest, status)
select id, pg_temp.key(30), sha256('synthetic'::bytea), 'local', '{"marker":"P02-PRIVATE-PAYLOAD-CANARY"}', 'previewed' from fixture;
insert into study_sessions (learner_id, session_id, opened_at, local_date, timezone, skill, status, revision)
select id, pg_temp.key(10), '2026-11-29 00:00+00', '2026-11-29', 'UTC', 'vocabulary', 'active', 1 from fixture;
insert into learning_items (learner_id, entry_key, expression, normalized_expression, normalization_version,
                            pos, sense_key, kind, first_studied_date, first_session_id)
select id, 'bank|noun|river', 'bank', 'bank', 'v1', 'noun', 'river', 'vocabulary', '2026-11-29', pg_temp.key(10) from fixture;
insert into submission_batches (learner_id, batch_id, event_count)
select id, pg_temp.key(40), 1 from fixture;
insert into learning_events
  (learner_id, event_id, batch_id, batch_position, event_type, contract_version, policy_version,
   observed_at, local_date, timezone, utc_offset_seconds, session_id, source_ref_id, expected_revision,
   committed_revision, commit_sequence, payload, payload_hash, consent_basis, consent_version)
select id, pg_temp.key(slot), pg_temp.key(40), 1, 'ITEM_ASSESSED', 1, 'srs-v1-draft',
       '2026-11-29 00:00+00', '2026-11-29', 'UTC', 0, pg_temp.key(10), pg_temp.key(20), 0, 1, 1,
       data, sha256(convert_to(data::text, 'UTF8')), 'explicit', 0
from fixture cross join (values ('{"entry_key":"bank|noun|river","assessment_kind":"review","outcome":"recalled",
  "assistance":"none","new_context":false,"evidence":"P02-PRIVATE-PAYLOAD-CANARY"}'::jsonb)) p(data);

-- The remaining projections are row-security fixtures. Reducer-level event lineage is outside P02.
insert into item_sources select id, 'bank|noun|river', pg_temp.key(20), pg_temp.key(slot), 'synthetic' from fixture;
insert into vocabulary_state (learner_id, entry_key, policy_version, revision)
select id, 'bank|noun|river', 'srs-v1-draft', 1 from fixture;
insert into review_history (learner_id, event_id, entry_key, local_date, assessment_kind, timing, outcome,
                            new_level, counted_review, counted_lapse)
select id, pg_temp.key(slot), 'bank|noun|river', '2026-11-29', 'review', 'due', 'recalled', 2, true, false from fixture;
insert into practice_attempts (learner_id, attempt_id, event_id, session_id, skill, assessment_status)
select id, pg_temp.key(50), pg_temp.key(slot), pg_temp.key(10), 'reading', 'unassessed' from fixture;
insert into attempt_items (learner_id, attempt_id, item_id, verification)
select id, pg_temp.key(50), 'SYNTH-Q1', 'unverified' from fixture;
insert into error_groups (learner_id, group_id, error_signature, signature_version, skill, category, status)
select id, pg_temp.key(60), 'synthetic', 'v1', 'reading', 'scope', 'open' from fixture;
insert into error_occurrences (learner_id, error_id, event_id, group_id, session_id, observed_evidence)
select id, pg_temp.key(61), pg_temp.key(slot), pg_temp.key(60), pg_temp.key(10), 'synthetic' from fixture;
insert into error_retests (learner_id, event_id, group_id)
select id, pg_temp.key(slot), pg_temp.key(60) from fixture;
insert into unit_progress (learner_id, track_id, unit_key, event_id, status)
select id, 'SYNTH', 'SYNTH-UNIT', pg_temp.key(slot), 'partial' from fixture;
insert into topic_progress (learner_id, topic_id, event_id, status)
select id, 'SYNTH-TOPIC', pg_temp.key(slot), 'partial' from fixture;
