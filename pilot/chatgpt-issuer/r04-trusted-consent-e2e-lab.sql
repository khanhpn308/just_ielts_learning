-- DISPOSABLE CI ONLY. Never execute against a hosted database.
-- Existing guard and approval helpers must be installed. Allow only the
-- fixed synthetic first-save operations in this disposable test.
BEGIN;
DO $release$
DECLARE p record; f regprocedure; original text; meta jsonb; actual jsonb;
 old_guard text := 'or operation is distinct from ''snapshot''';
BEGIN
 FOR p IN SELECT * FROM (VALUES
  ('ielts_p064_private.request_v1(jsonb,text,jsonb)',
   'or operation is null or operation not in (''snapshot'',''issue'',''check_submission'')'),
  ('ielts_p065_private.request_v1(jsonb,text,jsonb)',
   'or operation is null or operation not in (''snapshot'',''activity'',''present_activity'',''reject_activity'',''observe'',''uncertain'',''authorize'',''register'',''read'',''execute'',''list'',''receipt'')')
 ) AS v(signature,replacement)
 LOOP
  f:=to_regprocedure(p.signature);
  SELECT pg_get_functiondef(oid),jsonb_build_array(proowner,proacl,proconfig,prosecdef,provolatile,proparallel)
    INTO original,meta FROM pg_proc WHERE oid=f;
  IF f IS NULL OR strpos(original,'R04 single-session pilot boundary')=0
     OR strpos(original,'ielts_r04_approval.')=0
     OR (length(original)-length(replace(original,old_guard,'')))<>length(old_guard)
  THEN RAISE EXCEPTION 'R04_E2E_RELEASE_ANCHOR'; END IF;
  EXECUTE replace(original,old_guard,p.replacement);
  SELECT jsonb_build_array(proowner,proacl,proconfig,prosecdef,provolatile,proparallel)
    INTO actual FROM pg_proc WHERE oid=f;
  IF actual IS DISTINCT FROM meta THEN RAISE EXCEPTION 'R04_E2E_RELEASE_METADATA'; END IF;
 END LOOP;
END
$release$;
COMMIT;
