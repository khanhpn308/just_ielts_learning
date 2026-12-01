-- Synthetic-only extension of the existing private save pipeline.
-- Not a hosted migration. Requires the already provisioned disposable lab.
BEGIN;
DO $patch$
DECLARE
  change record;
  target regprocedure;
  original text;
  original_meta jsonb;
  final_meta jsonb;
BEGIN
  IF current_database() <> 'postgres' OR NOT EXISTS (
      SELECT FROM ielts_p03_private.synthetic_deployment
      WHERE issuer = 'http://p03-synthetic.invalid/auth'
  ) THEN RAISE EXCEPTION 'DISPOSABLE_LAB_REQUIRED'; END IF;
  FOR change IN SELECT * FROM (VALUES
    ($sig$ielts_p063_private.attest_v1(uuid,uuid,uuid,uuid,bigint,jsonb)$sig$, $old$or event_doc->>'policy_version' is distinct from 'learning-policy-v1'$old$, $new$or event_doc->>'policy_version' is distinct from
      (case when kind = 'ERROR_OBSERVED' then 'p03-synthetic-v1' else 'learning-policy-v1' end)$new$),
    ($sig$ielts_p063_private.attest_v1(uuid,uuid,uuid,uuid,bigint,jsonb)$sig$, $old$('ITEM_ASSESSED','OBJECTIVE_EXACT_FORM')), false)$old$, $new$('ITEM_ASSESSED','OBJECTIVE_EXACT_FORM'), ('ERROR_OBSERVED','OBJECTIVE_ERROR_OBSERVED')), false)$new$),
    ($sig$ielts_p063_private.attest_v1(uuid,uuid,uuid,uuid,bigint,jsonb)$sig$, $old$('ITEM_REENCOUNTERED','encounter'), ('ITEM_ASSESSED','submit')), false)$old$, $new$('ITEM_REENCOUNTERED','encounter'), ('ITEM_ASSESSED','submit'), ('ERROR_OBSERVED','submit')), false)$new$),
    ($sig$ielts_p063_private.attest_v1(uuid,uuid,uuid,uuid,bigint,jsonb)$sig$, $old$case when kind = 'ITEM_ASSESSED' then 'EX-AUTH-VOC-EDU-01:3'$old$, $new$case when kind in ('ITEM_ASSESSED','ERROR_OBSERVED') then 'EX-AUTH-VOC-EDU-01:3'$new$),
    ($sig$ielts_p063_private.attest_v1(uuid,uuid,uuid,uuid,bigint,jsonb)$sig$, $old$or event_doc #>> '{payload,entry_key}' is null$old$, $new$or (kind <> 'ERROR_OBSERVED' and event_doc #>> '{payload,entry_key}' is null)
    or (kind = 'ERROR_OBSERVED' and (
      not coalesce(captured->>'mode' in ('independent','assisted'),false)
      or evidence->'eligible' is distinct from 'false'::jsonb
      or (event_doc->'payload') - array['error_id','group_id','error_signature','signature_version','skill','category','question_type','observed_evidence'] <> '{}'
      or event_doc #>> '{payload,error_id}' is distinct from event_doc->>'event_id'
      or event_doc #>> '{payload,skill}' is distinct from 'vocabulary'
      or event_doc #>> '{payload,question_type}' is distinct from 'contextual_cloze'
      or event_doc #>> '{payload,signature_version}' is distinct from 'p03-synthetic-category-v1'
      or event_doc #>> '{payload,observed_evidence}' is distinct from 'p06-3-authored-exact-form-v1'
      or event_doc #>> '{payload,error_signature}' is distinct from
          concat_ws(':','vocabulary',event_doc #>> '{payload,category}','contextual_cloze')
      or nullif(event_doc #>> '{payload,category}','') is null
      or (event_doc #>> '{payload,group_id}')::uuid is null))$new$),
    ($sig$ielts_p063_private.attest_v1(uuid,uuid,uuid,uuid,bigint,jsonb)$sig$, $old$and a.record #>> '{event,payload,entry_key}' = event_doc #>> '{payload,entry_key}'$old$, $new$and (kind = 'ERROR_OBSERVED' or a.record #>> '{event,payload,entry_key}' = event_doc #>> '{payload,entry_key}')$new$),
    ($sig$ielts_p063_private.attest_v1(uuid,uuid,uuid,uuid,bigint,jsonb)$sig$, $old$if intro is null or (kind = 'ITEM_ASSESSED' and ($old$, $new$if intro is null or (kind in ('ITEM_ASSESSED','ERROR_OBSERVED') and ($new$),
    ($sig$ielts_p063_private.attest_v1(uuid,uuid,uuid,uuid,bigint,jsonb)$sig$, $old$'policy_version','learning-policy-v1'),'write_authorized',false)$old$, $new$'policy_version',event_doc->>'policy_version'),'write_authorized',false)$new$),
    ($sig$ielts_p064_private.request_v1(jsonb,text,jsonb)$sig$, $old$and v.policy_version = i.policy_version and i.entry_key = a.record #>> '{event,payload,entry_key}'$old$, $new$and v.policy_version = i.policy_version and (a.record->>'scope' = 'OBJECTIVE_ERROR_OBSERVED'
             or i.entry_key = a.record #>> '{event,payload,entry_key}')$new$),
    ($sig$ielts_p064_private.request_v1(jsonb,text,jsonb)$sig$, $old$elsif event->>'event_type' in ('ITEM_INTRODUCED','ITEM_REENCOUNTERED','ITEM_ASSESSED')
         and event->>'policy_version' = 'learning-policy-v1' and evidence_ref->>'kind' = 'attestation'$old$, $new$elsif ((event->>'event_type' in ('ITEM_INTRODUCED','ITEM_REENCOUNTERED','ITEM_ASSESSED')
         and event->>'policy_version' = 'learning-policy-v1')
         or (event->>'event_type' = 'ERROR_OBSERVED' and event->>'policy_version' = 'p03-synthetic-v1'
             and scope->>'resource' = 'urn:ielts:p06-4:local' and mode in ('manual','pause_save','session_end')))
         and evidence_ref->>'kind' = 'attestation'$new$),
    ($sig$ielts_p064_private.request_v1(jsonb,text,jsonb)$sig$, $old$or proof.observation_id::text is distinct from evidence_ref->>'id'$old$, $new$or (event->>'event_type' = 'ERROR_OBSERVED' and proof.record->>'scope' is distinct from 'OBJECTIVE_ERROR_OBSERVED')
           or proof.observation_id::text is distinct from evidence_ref->>'id'$new$),
    ($sig$ielts_p064_private.request_v1(jsonb,text,jsonb)$sig$, $old$and v.policy_version = 'learning-policy-v1' and i.entry_key = event #>> '{payload,entry_key}'$old$, $new$and v.policy_version = 'learning-policy-v1' and (event->>'event_type' = 'ERROR_OBSERVED'
                   or i.entry_key = event #>> '{payload,entry_key}')$new$),
    ($sig$ielts_p065_private.serialize_capture()$sig$, $old$when coalesce((new.record->>'eligible')::boolean,false) then 'VALIDATED'$old$, $new$when coalesce((new.record->>'eligible')::boolean,false) or new.record->>'scope' = 'OBJECTIVE_ERROR_OBSERVED' then 'VALIDATED'$new$),
    ($sig$ielts_p065_private.request_v1(jsonb,text,jsonb)$sig$, $old$and coalesce((t.record->>'eligible')::boolean,false)$old$, $new$and (coalesce((t.record->>'eligible')::boolean,false) or t.record->>'scope' = 'OBJECTIVE_ERROR_OBSERVED')$new$),
    ($sig$ielts_p065_private.request_v1(jsonb,text,jsonb)$sig$, $old$if event->>'policy_version' = 'learning-policy-v1' and not exists ($old$, $new$if (event->>'policy_version' = 'learning-policy-v1' or event->>'event_type' = 'ERROR_OBSERVED') and not exists ($new$),
    ($sig$ielts_p065_private.request_v1(jsonb,text,jsonb)$sig$, $old$          manifest->'evidence'->(event_offset+position-1));
        update ielts_p065_private.session_activities a$old$, $new$          manifest->'evidence'->(event_offset+position-1));
      elsif event_row.event_type = 'ERROR_OBSERVED' then
        if event_row.policy_version <> 'p03-synthetic-v1' or scope->>'resource' <> 'urn:ielts:p06-4:local'
           or manifest->>'consent_basis' <> 'explicit'
           or not exists (
             select from ielts_p063_private.attestations a
             cross join lateral (select manifest->'evidence'->(event_offset+position-1) as ref) r
             where (a.owner_id,a.installation_id,a.session_id,a.event_id) =
                 (owner,installation,request_scope.session_id,event_row.event_id)
               and a.record->>'scope' = 'OBJECTIVE_ERROR_OBSERVED'
               and a.observation_id::text = r.ref->>'id'
               and a.record->>'introduction_event_id' = r.ref->>'depends_on'
               and a.event_digest = r.ref->>'event_digest' and a.evidence_digest = r.ref->>'evidence_digest'
               and a.event_digest = encode(sha256(convert_to(event::text,'UTF8')),'hex')
               and a.evidence_digest = encode(sha256(convert_to(a.record::text,'UTF8')),'hex')
               and (a.record->'event')::text = event::text
           ) then raise exception 'EVIDENCE_MISMATCH' using errcode = 'P0301'; end if;
      end if;
      if event_row.policy_version = 'learning-policy-v1' or event_row.event_type = 'ERROR_OBSERVED' then
        update ielts_p065_private.session_activities a$new$)
  ) AS specs(signature, old_body, new_body)
  LOOP
    target := to_regprocedure(change.signature);
    IF target IS NULL THEN RAISE EXCEPTION 'ERROR_EVENT_FUNCTION_MISSING'; END IF;
    SELECT jsonb_build_array(proowner,proacl,proconfig,prosecdef,provolatile,proparallel)
      INTO original_meta FROM pg_proc WHERE oid=target;
    original := pg_get_functiondef(target);
    IF (length(original)-length(replace(original,change.old_body,''))) <> length(change.old_body)
      THEN RAISE EXCEPTION 'ERROR_EVENT_ANCHOR_MISMATCH'; END IF;
    EXECUTE replace(original,change.old_body,change.new_body);
    SELECT jsonb_build_array(proowner,proacl,proconfig,prosecdef,provolatile,proparallel)
      INTO final_meta FROM pg_proc WHERE oid=target;
    IF final_meta IS DISTINCT FROM original_meta THEN
      RAISE EXCEPTION 'ERROR_EVENT_METADATA_CHANGED';
    END IF;
  END LOOP;
END
$patch$;

-- The existing P03 projector requires these exact privileges when invoked by
-- the private durable executor. Use the same enrolled-owner predicate as the
-- other P065 projections; no public or hosted permissions are introduced.
GRANT SELECT, INSERT ON learner_private.error_groups TO ielts_p065_executor;
GRANT INSERT ON learner_private.error_occurrences TO ielts_p065_executor;
GRANT UPDATE (last_seen, next_action) ON learner_private.error_groups TO ielts_p065_executor;
CREATE POLICY p065_error_group_read ON learner_private.error_groups
  FOR SELECT TO ielts_p065_executor
  USING (ielts_p065_private.save_owner(learner_id));
CREATE POLICY p065_error_group_insert ON learner_private.error_groups
  FOR INSERT TO ielts_p065_executor
  WITH CHECK (ielts_p065_private.save_owner(learner_id));
CREATE POLICY p065_error_group_update ON learner_private.error_groups
  FOR UPDATE TO ielts_p065_executor
  USING (ielts_p065_private.save_owner(learner_id))
  WITH CHECK (ielts_p065_private.save_owner(learner_id));
CREATE POLICY p065_error_occurrence_insert ON learner_private.error_occurrences
  FOR INSERT TO ielts_p065_executor
  WITH CHECK (ielts_p065_private.save_owner(learner_id));
COMMIT;
