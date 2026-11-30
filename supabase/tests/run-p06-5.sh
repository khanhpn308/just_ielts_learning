#!/usr/bin/env bash
set -euo pipefail
umask 077
cd -- "$(dirname -- "$0")/../.."
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=tutor/p06-5:tutor/p06-4:tutor/p06-3:tutor/p06-2:supabase/p04:supabase/p06-1:supabase/p02
[[ $(docker context inspect default --format '{{.Endpoints.docker.Host}}') == unix:///var/run/docker.sock ]]
unset DOCKER_HOST DOCKER_CONTEXT COMPOSE_PROJECT_NAME COMPOSE_FILE COMPOSE_PROFILES COMPOSE_ENV_FILES
unset P02_DB_PASSWORD P02_AUTH_DB_PASSWORD P02_REST_DB_PASSWORD P02_JWT_SECRET

lab=$(mktemp -d)
project="ielts-p065-$(basename "$lab" | cut -d. -f2 | tr '[:upper:]' '[:lower:]')"
compose=(docker --context default compose -p "$project" --env-file "$lab/lab.env"
  -f supabase/p02/compose.yaml -f supabase/p03/compose.yaml)
cleanup() {
  "${compose[@]}" down --volumes >/dev/null
  rm -rf -- "$lab"
}
trap cleanup EXIT
python3.12 - <<'PY' > "$lab/lab.env"
import secrets

for key in ("DB_PASSWORD", "AUTH_DB_PASSWORD", "REST_DB_PASSWORD", "JWT_SECRET",
            "LEARNER_A_PASSWORD", "LEARNER_B_PASSWORD", "EVIDENCE_A_PASSWORD", "EVIDENCE_B_PASSWORD", "SAVE_PASSWORD", "SETTINGS_PASSWORD"):
    print(f"P02_{key}={secrets.token_hex(32)}")
PY
"${compose[@]}" up -d db auth
auth=$("${compose[@]}" port auth 9999)
[[ $auth == 127.0.0.1:* ]]
python3 supabase/tests/p02_http.py "$lab/lab.env" provision "${auth##*:}"
psql_lab() {
  "${compose[@]}" exec -T db psql -h 127.0.0.1 -X -d postgres -v ON_ERROR_STOP=1 "$@"
}
psql_lab -U postgres -Atc 'select version()'
for migration in supabase/migrations/*_p0[12345]_*.sql supabase/migrations/*_p06_3_evidence.sql supabase/migrations/*_p06_4_save_authorization.sql supabase/migrations/*_p06_5_durable_submission.sql; do
  psql_lab -U postgres --single-transaction < "$migration" >/dev/null
done
psql_lab -U postgres -Atc "
  select not has_schema_privilege(
    'authenticated',
    'ielts_p065_private',
    'usage')
    and not exists (select from ielts_p065_private.lab_owners)
    and not exists (select from pg_roles where rolname = 'ielts_p065_executor'
      and (rolcanlogin or rolbypassrls or rolsuper))
    and not exists (select from pg_class c join pg_namespace n on c.relnamespace=n.oid
      where n.nspname='ielts_p065_private' and c.relkind='r'
        and (not c.relrowsecurity or not c.relforcerowsecurity))
    and exists (select from pg_policy where polname='p064_no_synthetic_bypass' and not polpermissive)
    and not has_function_privilege('authenticated','ielts_p065_private.request_v1(jsonb,text,jsonb)','execute')
    and not has_function_privilege('anon','ielts_p065_private.request_v1(jsonb,text,jsonb)','execute')
    and not has_function_privilege('service_role','ielts_p065_private.request_v1(jsonb,text,jsonb)','execute')
" | grep -qx t
printf '%s\n' 'PASS default migration has no enabled durable executor'
psql_lab -U supabase_admin --single-transaction < supabase/p02/auth-grants.sql >/dev/null
psql_lab -U supabase_admin --single-transaction < supabase/tests/p03_auth_grants.sql >/dev/null
psql_lab -U supabase_admin --single-transaction < supabase/p06-3/auth-lab.sql >/dev/null
psql_lab -U supabase_admin --single-transaction < supabase/p06-4/auth-lab.sql >/dev/null
psql_lab -U supabase_admin --single-transaction < supabase/p06-5/auth-lab.sql >/dev/null
psql_lab -U postgres --single-transaction < supabase/tests/p03_fixtures.sql >/dev/null
"${compose[@]}" up -d rest
rest=$("${compose[@]}" port rest 3000)
[[ $rest == 127.0.0.1:* ]]
export P02_AUTH_URL="http://$auth" P02_REST_URL="http://$rest" P02_ISSUER=http://p03-synthetic.invalid/auth
export P05_REST_URL="http://$rest"
python3.12 supabase/tests/p06_5_submission.py "$lab/lab.env" "$P02_AUTH_URL" "$P02_REST_URL" \
  "$lab/lab.env" "$P02_AUTH_URL" "${compose[@]}"

psql_lab -U postgres -At < supabase/p06-5/operational-manifest.sql > "$lab/operational-original"
psql_lab -U supabase_admin -c 'create database p065_recovery template template0' >/dev/null
"${compose[@]}" exec -T db pg_dump -h 127.0.0.1 -U supabase_admin -d postgres --format=custom |
  "${compose[@]}" exec -T db pg_restore -h 127.0.0.1 -U supabase_admin -d p065_recovery --exit-on-error
for pass in 1 2; do
  psql_lab -U postgres -d p065_recovery < supabase/p06-5/replay.sql > "$lab/replay-$pass"
  psql_lab -U postgres -d p065_recovery -At < supabase/p06-5/operational-manifest.sql > "$lab/operational-$pass"
  cmp "$lab/operational-original" "$lab/operational-$pass"
done
cmp "$lab/replay-1" "$lab/replay-2"
printf '%s\n' 'PASS two isolated-clone replays preserved canonical projections and private operational state'
