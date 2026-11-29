#!/usr/bin/env bash
set -euo pipefail
umask 077
export PYTHONDONTWRITEBYTECODE=1
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."

[[ $(docker context inspect default --format '{{.Endpoints.docker.Host}}') == unix:///var/run/docker.sock ]]
unset DOCKER_HOST DOCKER_CONTEXT COMPOSE_PROJECT_NAME COMPOSE_FILE COMPOSE_PROFILES COMPOSE_ENV_FILES
unset P02_DB_PASSWORD P02_AUTH_DB_PASSWORD P02_REST_DB_PASSWORD P02_JWT_SECRET
lab=$(mktemp -d)
project="ielts-p03-${lab##*.}"
compose=(docker --context default compose -p "${project,,}" --env-file "$lab/lab.env"
  -f supabase/p02/compose.yaml -f supabase/p03/compose.yaml)
foreign=(docker --context default compose -p "${project,,}-foreign" --env-file "$lab/foreign.env"
  -f supabase/p02/compose.yaml -f supabase/p03/compose.yaml)
cleanup() {
  "${compose[@]}" down --volumes >/dev/null
  "${foreign[@]}" down --volumes >/dev/null
  rm -rf -- "$lab"
}
trap cleanup EXIT

create_credentials() {
python3 - <<'PY'
import secrets

for name in ("DB_PASSWORD", "AUTH_DB_PASSWORD", "REST_DB_PASSWORD", "JWT_SECRET",
             "LEARNER_A_PASSWORD", "LEARNER_B_PASSWORD"):
    print(f"P02_{name}={secrets.token_hex(32)}")
PY
}
create_credentials > "$lab/lab.env"
create_credentials > "$lab/foreign.env"
"${compose[@]}" up -d db auth
"${foreign[@]}" up -d db auth
foreign_auth_port=$("${foreign[@]}" port auth 9999)
[[ $foreign_auth_port == 127.0.0.1:* ]]
python3 supabase/tests/p02_http.py "$lab/foreign.env" provision "${foreign_auth_port##*:}"
auth_port=$("${compose[@]}" port auth 9999)
[[ $auth_port == 127.0.0.1:* ]]
python3 supabase/tests/p02_http.py "$lab/lab.env" provision "${auth_port##*:}"

psql_lab() {
  "${compose[@]}" exec -T db psql -h 127.0.0.1 -X -v ON_ERROR_STOP=1 "$@"
}
psql_lab -U postgres -d postgres -c 'select version(), current_user'
for migration in supabase/migrations/*_p0[123]_*.sql; do
  printf 'Applying %s\n' "${migration##*/}"
  psql_lab -U postgres -d postgres --single-transaction < "$migration" >/dev/null
done
psql_lab -U postgres -d postgres -Atc "
  select not has_schema_privilege('authenticated','ielts_p03_api','usage')
    and not has_function_privilege('authenticated','ielts_p03_api.submit_learning_events(json)','execute')
    and not exists (select from ielts_p03_private.synthetic_deployment)" | grep -qx t
printf '%s\n' 'PASS migration alone leaves the write RPC disabled'
psql_lab -U supabase_admin -d postgres --single-transaction < supabase/p02/auth-grants.sql
psql_lab -U supabase_admin -d postgres --single-transaction < supabase/tests/p03_auth_grants.sql
psql_lab -U postgres -d postgres --single-transaction < supabase/tests/p03_fixtures.sql

"${compose[@]}" up -d rest
rest_port=$("${compose[@]}" port rest 3000)
[[ $rest_port == 127.0.0.1:* ]]
python3 supabase/tests/p03_http.py "$lab/lab.env" "http://$auth_port" "http://$rest_port" \
  "$lab/foreign.env" "http://$foreign_auth_port" "${compose[@]}"

# Take a consistent snapshot after stopping learner traffic. The Supabase image
# keeps database workers connected, so use dump/restore instead of CREATE DATABASE ... TEMPLATE postgres.
"${compose[@]}" stop rest auth
psql_lab -U supabase_admin -d template1 -c 'create database p03_recovery template template0'
"${compose[@]}" exec -T db pg_dump -h 127.0.0.1 -U supabase_admin -d postgres --format=custom |
  "${compose[@]}" exec -T db pg_restore -h 127.0.0.1 -U supabase_admin -d p03_recovery --exit-on-error
if psql_lab -U postgres -d postgres < supabase/p03/replay.sql > "$lab/live-replay.log" 2>&1; then
  echo 'Replay unexpectedly accepted the source database.' >&2
  exit 1
fi
grep -q 'replay requires the isolated P03 recovery database' "$lab/live-replay.log"
printf '%s\n' 'PASS replay refuses the learner-facing database'
for pass in 1 2; do
  printf 'Replay pass %s\n' "$pass"
  psql_lab -U postgres -d p03_recovery < supabase/p03/replay.sql
done

# The verifier must refuse mismatched projections and leave the clone's prior state intact.
psql_lab -U postgres -d p03_recovery -c "update learner_private.track_state set unfinished_item='REPLAY-PROBE'
  where track_id='P03-TRACK'"
if psql_lab -U postgres -d p03_recovery < supabase/p03/replay.sql > "$lab/rejected-replay.log" 2>&1; then
  echo 'Replay unexpectedly accepted unequal projections.' >&2
  exit 1
fi
grep -q 'projection counts or hashes differ' "$lab/rejected-replay.log"
psql_lab -U postgres -d p03_recovery -Atc "select exists (select from learner_private.track_state
  where unfinished_item='REPLAY-PROBE')" | grep -qx t
printf '%s\n' 'PASS replay mismatch refused publication and rolled back the clone transaction'

# An owner sequence gap must be detected before the script modifies projections.
psql_lab -U postgres -d p03_recovery -c "delete from learner_private.learning_events where commit_sequence=316"
if psql_lab -U postgres -d p03_recovery < supabase/p03/replay.sql > "$lab/missing-event.log" 2>&1; then
  echo 'Replay unexpectedly accepted a missing canonical event.' >&2
  exit 1
fi
grep -q 'revision or sequence mismatch' "$lab/missing-event.log"
printf '%s\n' 'PASS replay detects a canonical sequence gap'
