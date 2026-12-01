-- R04.7C.10 DISPOSABLE CI ONLY. Do not deploy as a hosted migration.
-- Independent operator approval records. No learner or runtime provisioning.
-- The operator is trusted for this isolated synthetic pilot, not a product user flow.
BEGIN;
SET LOCAL ROLE postgres;
CREATE SCHEMA ielts_r04_approval AUTHORIZATION postgres;
REVOKE ALL ON SCHEMA ielts_r04_approval FROM PUBLIC,anon,authenticated,service_role,ielts_p063_ingress,ielts_p064_save,ielts_p064_settings;
CREATE TABLE ielts_r04_approval.approvals (
 approval_id uuid PRIMARY KEY,
 grant_id uuid NOT NULL UNIQUE,
 scope jsonb NOT NULL,
 request_body jsonb NOT NULL,
 approved_revision bigint NOT NULL CHECK (approved_revision>=0),
 approved_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 expires_at timestamptz NOT NULL,
 consumed_xid xid8,
 CHECK (expires_at>approved_at AND expires_at<=approved_at+interval '5 minutes'),
 CHECK ((jsonb_typeof(scope)='object' AND jsonb_typeof(request_body)='object'
   AND request_body #>> '{confirmation,id}'=approval_id::text
   AND request_body->>'grant_id'=grant_id::text
   AND request_body #>> '{confirmation,decision}'='approved'
   AND request_body #>> '{confirmation,proposal_digest}' ~ '^[0-9a-f]{64}$'
   AND request_body #>> '{manifest,mode}'='manual'
   AND request_body #>> '{manifest,consent_basis}'='explicit'
   AND request_body #>> '{manifest,initial_owner_revision}'=approved_revision::text
   AND request_body #>> '{manifest,action_id}'=request_body #>> '{action,id}'
   AND request_body #>> '{manifest,owner_id}'=scope->>'owner_id'
   AND request_body #>> '{manifest,installation_id}'=scope->>'installation_id'
   AND request_body #>> '{manifest,session_id}'=request_body->>'session_id'
   AND request_body #>> '{manifest,resource}'=scope->>'resource'
   AND scope->>'resource'='urn:ielts:r04:hosted-pilot'
   AND scope->>'client'='r04-native-qualification-v1'
   AND octet_length(request_body::text)<=2097152) IS TRUE)
);
ALTER TABLE ielts_r04_approval.approvals ENABLE ROW LEVEL SECURITY;
ALTER TABLE ielts_r04_approval.approvals FORCE ROW LEVEL SECURITY;
CREATE POLICY operator_only ON ielts_r04_approval.approvals FOR ALL TO postgres USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE ielts_r04_approval.approvals FROM PUBLIC,anon,authenticated,service_role,ielts_p063_ingress,ielts_p064_save,ielts_p064_settings,ielts_p064_authority,ielts_p065_executor;
GRANT USAGE ON SCHEMA ielts_r04_approval TO ielts_p064_authority,ielts_p065_executor;

-- Only P065's existing executor can claim, after its native identity check
-- and learner revision lock. No public/API callable approval-creation helper.
CREATE FUNCTION ielts_r04_approval.claim_v1(p_scope jsonb,p_body jsonb,p_revision bigint)
RETURNS boolean LANGUAGE plpgsql VOLATILE SECURITY DEFINER SET search_path=pg_catalog,pg_temp
AS $claim$
DECLARE claimed integer;
BEGIN
 UPDATE ielts_r04_approval.approvals a SET consumed_xid=pg_current_xact_id()
 WHERE a.approval_id::text=p_body #>> '{confirmation,id}'
   AND a.grant_id::text=p_body->>'grant_id'
   AND a.scope=p_scope AND a.request_body=p_body
   AND a.approved_revision=p_revision AND a.consumed_xid IS NULL
   AND a.approved_at<=clock_timestamp() AND a.expires_at>clock_timestamp()
   AND coalesce((p_scope->>'jwt_expiry')::bigint>extract(epoch FROM clock_timestamp()),false);
 GET DIAGNOSTICS claimed=ROW_COUNT;
 RETURN claimed=1;
END
$claim$;

-- P064 may issue a grant only in the SAME transaction as a successful claim.
-- P065 strips the two activity-binding fields from the nested P064 request.
CREATE FUNCTION ielts_r04_approval.claimed_v1(p_scope jsonb,p_body jsonb,p_revision bigint)
RETURNS boolean LANGUAGE sql VOLATILE SECURITY DEFINER SET search_path=pg_catalog,pg_temp
AS $claimed$
 SELECT EXISTS(SELECT FROM ielts_r04_approval.approvals a
   WHERE a.approval_id::text=p_body #>> '{confirmation,id}'
     AND a.grant_id::text=p_body->>'grant_id'
     AND a.scope=p_scope
     AND a.request_body-ARRAY['expected_activity_revision','expected_activity_digest']=p_body
     AND a.approved_revision=p_revision
     AND a.consumed_xid=pg_current_xact_id_if_assigned()
     AND a.approved_at<=clock_timestamp() AND a.expires_at>clock_timestamp()
     AND coalesce((p_scope->>'jwt_expiry')::bigint>extract(epoch FROM clock_timestamp()),false))
$claimed$;
REVOKE ALL ON FUNCTION ielts_r04_approval.claim_v1(jsonb,jsonb,bigint),ielts_r04_approval.claimed_v1(jsonb,jsonb,bigint) FROM PUBLIC,anon,authenticated,service_role,ielts_p063_ingress,ielts_p064_save,ielts_p064_settings,ielts_p064_authority,ielts_p065_executor;
GRANT EXECUTE ON FUNCTION ielts_r04_approval.claim_v1(jsonb,jsonb,bigint) TO ielts_p065_executor;
GRANT EXECUTE ON FUNCTION ielts_r04_approval.claimed_v1(jsonb,jsonb,bigint) TO ielts_p064_authority;
RESET ROLE;

-- Candidate integration, deliberately leaves snapshot-only guards intact.
-- Subsequent writer release must replace those guards in a separate reviewed
-- change. Existing local resource is unaffected. No approval row is inserted.
DO $integration$
DECLARE
 p record;
 f regprocedure;
 old_body text;
 new_body text;
 old_meta jsonb;
 new_meta jsonb;
 anchor text;
 replacement text;
BEGIN
 FOR p IN SELECT * FROM (VALUES
 ('ielts_p065_private.request_v1(jsonb,text,jsonb)',
  $old$      response := ielts_p064_private.request_v1(scope,'issue',body - array['expected_activity_revision','expected_activity_digest']);
      if response->>'status' is distinct from 'AUTHORIZED_PENDING' then return response; end if;$old$,
  $new$      if scope->>'resource' = 'urn:ielts:r04:hosted-pilot' and not ielts_r04_approval.claim_v1(scope,body,profile.revision) then
        raise insufficient_privilege;
      end if;
      response := ielts_p064_private.request_v1(scope,'issue',body - array['expected_activity_revision','expected_activity_digest']);
      if response->>'status' is distinct from 'AUTHORIZED_PENDING' then
        if scope->>'resource' = 'urn:ielts:r04:hosted-pilot' then raise insufficient_privilege; end if;
        return response;
      end if;$new$),
 ('ielts_p064_private.request_v1(jsonb,text,jsonb)',
  $old$  insert into ielts_p064_private.grants (learner_id,grant_id,scope,action,confirmation,manifest,manifest_digest,issued_at,expires_at)$old$,
  $new$  if scope->>'resource' = 'urn:ielts:r04:hosted-pilot' and not ielts_r04_approval.claimed_v1(scope,body,profile.revision) then
    raise insufficient_privilege;
  end if;
  insert into ielts_p064_private.grants (learner_id,grant_id,scope,action,confirmation,manifest,manifest_digest,issued_at,expires_at)$new$)
 ) AS specs(signature,anchor,replacement)
 LOOP
  f:=to_regprocedure(p.signature);
  SELECT pg_get_functiondef(oid),jsonb_build_array(proowner,proacl,proconfig,prosecdef,provolatile,proparallel)
    INTO old_body,old_meta FROM pg_proc WHERE oid=f;
  anchor:=replace(p.anchor,chr(13)||chr(10),chr(10));
  replacement:=replace(p.replacement,chr(13)||chr(10),chr(10));
  IF f IS NULL OR (length(old_body)-length(replace(old_body,anchor,'')))<>length(anchor)
     OR strpos(old_body,'R04 single-session pilot boundary')=0
     OR strpos(old_body,'ielts_r04_approval.')>0
  THEN RAISE EXCEPTION 'R04_APPROVAL_INTEGRATION_ANCHOR'; END IF;
  new_body:=replace(old_body,anchor,replacement);
  EXECUTE new_body;
  SELECT jsonb_build_array(proowner,proacl,proconfig,prosecdef,provolatile,proparallel)
    INTO new_meta FROM pg_proc WHERE oid=f;
  IF new_meta IS DISTINCT FROM old_meta THEN RAISE EXCEPTION 'R04_APPROVAL_METADATA_DRIFT'; END IF;
 END LOOP;
END
$integration$;
COMMIT;
