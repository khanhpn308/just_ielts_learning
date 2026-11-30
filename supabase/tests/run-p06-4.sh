#!/usr/bin/env bash
set -euo pipefail
umask 077
cd -- "$(dirname -- "$0")/../.."
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=tutor/p06-4:tutor/p06-3:tutor/p06-2:supabase/p04:supabase/p06-1:supabase/p02
[[ $(docker context inspect default --format '{{.Endpoints.docker.Host}}') == unix:///var/run/docker.sock ]]
unset DOCKER_HOST DOCKER_CONTEXT COMPOSE_PROJECT_NAME COMPOSE_FILE COMPOSE_PROFILES COMPOSE_ENV_FILES
unset P02_DB_PASSWORD P02_AUTH_DB_PASSWORD P02_REST_DB_PASSWORD P02_JWT_SECRET

lab=$(mktemp -d)
project="ielts-p064-$(basename "$lab" | cut -d. -f2 | tr '[:upper:]' '[:lower:]')"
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
for migration in supabase/migrations/*_p0[12345]_*.sql supabase/migrations/*_p06_3_evidence.sql supabase/migrations/*_p06_4_save_authorization.sql; do
  psql_lab -U postgres --single-transaction < "$migration" >/dev/null
done
psql_lab -U postgres -Atc "
  select not has_schema_privilege(
    'authenticated',
    'ielts_p064_private',
    'usage')
    and not exists (select from ielts_p064_private.enrollments)
    and not exists (select from pg_roles where rolname in
      ('ielts_p064_authority','ielts_p064_save','ielts_p064_settings') and rolcanlogin)
" | grep -qx t
printf '%s\n' 'PASS default migration has no enabled save authority'
psql_lab -U supabase_admin --single-transaction < supabase/p02/auth-grants.sql >/dev/null
psql_lab -U supabase_admin --single-transaction < supabase/tests/p03_auth_grants.sql >/dev/null
psql_lab -U supabase_admin --single-transaction < supabase/p06-3/auth-lab.sql >/dev/null
psql_lab -U supabase_admin --single-transaction < supabase/p06-4/auth-lab.sql >/dev/null
psql_lab -U postgres --single-transaction < supabase/tests/p03_fixtures.sql >/dev/null
"${compose[@]}" up -d rest
rest=$("${compose[@]}" port rest 3000)
[[ $rest == 127.0.0.1:* ]]
export P02_AUTH_URL="http://$auth" P02_REST_URL="http://$rest" P02_ISSUER=http://p03-synthetic.invalid/auth
export P05_REST_URL="http://$rest"
python3.12 supabase/tests/p06_4_consent.py "$lab/lab.env" "$P02_AUTH_URL" "$P02_REST_URL" \
  "$lab/lab.env" "$P02_AUTH_URL" "${compose[@]}"
