-- Project-owner rehearsal. This adds one exact-pilot RLS permission for the
-- independent approval login. It does not change runtime ACLs or learner rows.
BEGIN;
SET LOCAL search_path = pg_catalog, pg_temp;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';

DO $gate$
BEGIN
 IF current_user <> 'postgres' OR session_user <> 'postgres'
 OR NOT EXISTS (SELECT FROM pg_proc
   WHERE oid='ielts_p064_private.request_v1(jsonb,text,jsonb)'::regprocedure
     AND md5(prosrc)='d292ed449d77e1a7a1f4ed54a389e2ba' AND prosecdef)
 OR NOT EXISTS (SELECT FROM pg_proc
   WHERE oid='ielts_p065_private.request_v1(jsonb,text,jsonb)'::regprocedure
     AND md5(prosrc)='1181b7aea53e5528c6d5a5b6a4d83980' AND prosecdef)
 OR NOT EXISTS (SELECT FROM pg_class WHERE oid='ielts_r04_approval.approvals'::regclass
   AND relrowsecurity AND relforcerowsecurity AND relowner='postgres'::regrole)
 OR NOT EXISTS (SELECT FROM pg_policy WHERE polrelid='ielts_r04_approval.approvals'::regclass
   AND polname='exact_pilot_insert' AND polcmd='a' AND polroles=ARRAY['ielts_r04_operator'::regrole::oid]
   AND md5(pg_get_expr(polwithcheck,polrelid))='33dcb8537e67a9dbbb31d6e71146a7f9')
 OR EXISTS (SELECT FROM pg_policy WHERE polrelid='ielts_r04_approval.approvals'::regclass
   AND polname NOT IN ('exact_pilot_insert','operator_only'))
 OR EXISTS (SELECT FROM pg_roles r WHERE rolname IN ('ielts_r04_ingress','ielts_r04_save',
     'ielts_cloud_oidc','ielts_p063_ingress','ielts_p064_save','ielts_p064_authority','ielts_p065_executor',
     'anon','authenticated','service_role')
   AND has_any_column_privilege(r.oid,'ielts_r04_approval.approvals','SELECT,INSERT,UPDATE'))
 OR NOT EXISTS (SELECT FROM learner_private.learner_profiles
   WHERE learner_id='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d' AND revision=2)
 OR EXISTS (SELECT FROM ielts_p03_private.synthetic_permissions WHERE can_write)
 OR has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','EXECUTE')
 THEN RAISE EXCEPTION 'DSE_CONTINUATION_BASELINE_MISMATCH'; END IF;
END
$gate$;

CREATE POLICY exact_pilot_continuation_insert ON ielts_r04_approval.approvals
 FOR INSERT TO ielts_r04_operator WITH CHECK ((
   session_user='ielts_r04_operator' AND approved_revision=2 AND consumed_xid IS NULL
   AND scope->>'owner_id'='6855d7d4-12b0-49db-a09c-f3f6b35a2d3d'
   AND scope->>'installation_id'='35a55b55-ab3e-4e32-a375-843ea602bdae'
   AND request_body->>'session_id'='c1ced769-165e-49c4-89fd-3390ef970153'
   AND (scope->>'jwt_expiry')::bigint > extract(epoch FROM clock_timestamp())
   AND request_body #> '{manifest,pending}'='[]'
   AND request_body #>> '{manifest,operation}'='append_observations'
   AND request_body #>> '{manifest,session_status}'='active'
   AND request_body ?& ARRAY['expected_activity_revision','expected_activity_digest']
   AND jsonb_array_length(request_body #> '{manifest,required_event_ids}')=1
   AND jsonb_array_length(request_body #> '{manifest,batches}')=1
   AND jsonb_array_length(request_body #> '{manifest,batches,0,document,events}')=1
   AND jsonb_array_length(request_body #> '{manifest,evidence}')=1
   AND request_body #>> '{manifest,evidence,0,kind}'='attestation'
   AND request_body #>> '{manifest,evidence,0,depends_on}'='a6f0035e-70f0-5d62-82aa-ed92d1e02e83'
   AND request_body #>> '{manifest,batches,0,document,events,0,event_type}'='ITEM_REENCOUNTERED'
   AND request_body #>> '{manifest,batches,0,document,events,0,policy_version}'='learning-policy-v1'
   AND request_body #>> '{manifest,batches,0,document,events,0,expected_revision}'='2'
   AND request_body #>> '{manifest,batches,0,document,events,0,event_id}'=request_body #>> '{manifest,required_event_ids,0}'
   AND request_body #>> '{manifest,batches,0,document,events,0,source,item_id}'='VOC-AUTH-EDU-001'
   AND request_body #>> '{manifest,batches,0,document,events,0,source,commit_sha}'='6d94fba4447b42eda8d2b9a782525a875258db16'
   AND request_body #>> '{manifest,batches,0,document,events,0,payload,evidence_type}'='authored-reencounter'
 ) IS TRUE);

SELECT 'DSE_CONTINUATION_POLICY_REHEARSED' AS result;
ROLLBACK;
