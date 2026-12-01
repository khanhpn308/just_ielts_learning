-- R04.7C.9 SESSION BOUNDARY CANDIDATE -- disposable CI only.
-- Do not apply directly on Cloud: requires separately verified owner workflow.
-- Restrict BOTH P064 and P065 before any state mutation or grant lookup.
-- A matching hosted pilot is snapshot-only pending independent approval.
-- No grants, enrollment changes, lab_owners insertion or writer activation.
BEGIN;
DO $patch$
DECLARE
 target regprocedure;
 signature text;
 original text;
 needle text := chr(10)||'begin'||chr(10)||'  if current_setting(''transaction_isolation'')';
 guard text := $guard$  -- R04 single-session pilot boundary; no durable approval yet.
  if session_user = 'ielts_r04_save' or scope->>'resource' = 'urn:ielts:r04:hosted-pilot' then
    if (scope->>'owner_id',scope->>'installation_id',scope->>'resource',scope->>'client',body->>'session_id')
       is distinct from ('6855d7d4-12b0-49db-a09c-f3f6b35a2d3d','35a55b55-ab3e-4e32-a375-843ea602bdae','urn:ielts:r04:hosted-pilot','r04-native-qualification-v1','c1ced769-165e-49c4-89fd-3390ef970153')
       or operation is distinct from 'snapshot' then
      raise insufficient_privilege;
    end if;
  end if;
$guard$;
 patched text;
 meta_before jsonb;
 meta_after jsonb;
BEGIN
 guard := replace(guard,chr(13)||chr(10),chr(10));
 IF strpos(guard,chr(13))>0 THEN RAISE EXCEPTION 'R04_SESSION_GUARD_LINE_ENDING'; END IF;
 FOREACH signature IN ARRAY ARRAY['ielts_p064_private.request_v1(jsonb,text,jsonb)',
                                   'ielts_p065_private.request_v1(jsonb,text,jsonb)']
 LOOP
   target := to_regprocedure(signature);
   IF target IS NULL THEN RAISE EXCEPTION 'R04_SESSION_GUARD_FUNCTION_MISSING'; END IF;
   SELECT pg_get_functiondef(oid),jsonb_build_array(proowner,proacl,proconfig,prosecdef,provolatile,proparallel)
     INTO original,meta_before FROM pg_proc WHERE oid=target;
   IF length(original)-length(replace(original,needle,''))<>length(needle)
      OR strpos(original,'R04 single-session pilot boundary')>0 THEN
     RAISE EXCEPTION 'R04_SESSION_GUARD_ANCHOR';
   END IF;
   patched := replace(original,needle,chr(10)||'begin'||chr(10)||guard||'  if current_setting(''transaction_isolation'')');
   EXECUTE patched;
   SELECT jsonb_build_array(proowner,proacl,proconfig,prosecdef,provolatile,proparallel)
     INTO meta_after FROM pg_proc WHERE oid=target;
   IF meta_after IS DISTINCT FROM meta_before THEN RAISE EXCEPTION 'R04_SESSION_GUARD_METADATA_DRIFT'; END IF;
 END LOOP;
END
$patch$;
COMMIT;
