#!/usr/bin/env bash
set -euo pipefail
umask 077
export PYTHONDONTWRITEBYTECODE=1
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
case ${1:-} in
  ''|--smoke|--scale|--mcp) ;;
  *) echo 'Usage: run-p05.sh [--smoke|--scale|--mcp]' >&2; exit 2 ;;
esac
[[ $(docker context inspect default --format '{{.Endpoints.docker.Host}}') == unix:///var/run/docker.sock ]]
unset DOCKER_HOST DOCKER_CONTEXT COMPOSE_PROJECT_NAME COMPOSE_FILE COMPOSE_PROFILES COMPOSE_ENV_FILES
unset P02_DB_PASSWORD P02_AUTH_DB_PASSWORD P02_REST_DB_PASSWORD P02_JWT_SECRET

lab=$(mktemp -d)
project="ielts-p05-${lab##*.}"
files=(-f supabase/p02/compose.yaml -f supabase/p03/compose.yaml -f supabase/p05/compose.yaml)
compose=(docker --context default compose -p "${project,,}" --env-file "$lab/lab.env" "${files[@]}")
foreign=(docker --context default compose -p "${project,,}-foreign" --env-file "$lab/foreign.env" "${files[@]}")
cleanup() {
  "${compose[@]}" down --volumes >/dev/null
  "${foreign[@]}" down --volumes >/dev/null
  rm -rf -- "$lab"
}
trap cleanup EXIT

for env_file in "$lab/lab.env" "$lab/foreign.env"; do
  python3 - <<'PY' > "$env_file"
import secrets

for name in ("DB_PASSWORD", "AUTH_DB_PASSWORD", "REST_DB_PASSWORD", "JWT_SECRET",
             "LEARNER_A_PASSWORD", "LEARNER_B_PASSWORD"):
    print(f"P02_{name}={secrets.token_hex(32)}")
PY
done

"${compose[@]}" up -d db auth
"${foreign[@]}" up -d db auth
auth_port=$("${compose[@]}" port auth 9999)
foreign_port=$("${foreign[@]}" port auth 9999)
[[ $auth_port == 127.0.0.1:* && $foreign_port == 127.0.0.1:* ]]
python3 supabase/tests/p02_http.py "$lab/lab.env" provision "${auth_port##*:}"
python3 supabase/tests/p02_http.py "$lab/foreign.env" provision "${foreign_port##*:}"

psql_lab() {
  "${compose[@]}" exec -T db psql -h 127.0.0.1 -X -d postgres -v ON_ERROR_STOP=1 "$@"
}
provision_retrieval() {
  local -n deployment=$1
  local psql=("${deployment[@]}" exec -T db psql -h 127.0.0.1 -X -d postgres -v ON_ERROR_STOP=1)
  "${psql[@]}" -U postgres -c 'select version()'
  for migration in supabase/migrations/*_p0[12345]_*.sql; do
    printf 'Applying %s\n' "${migration##*/}"
    "${psql[@]}" -U postgres --single-transaction < "$migration" >/dev/null
  done
  "${psql[@]}" -U postgres -Atc "
  select not has_schema_privilege('authenticated','ielts_p05_api','usage')
    and not has_function_privilege('authenticated','ielts_p05_api.retrieve_v1(json)','execute')
    and not exists (select from ielts_p05_private.installation)" | grep -qx t
  printf '%s\n' 'PASS P05 migration installs a disabled RPC'
  "${psql[@]}" -U supabase_admin --single-transaction < supabase/p02/auth-grants.sql
  "${psql[@]}" -U supabase_admin --single-transaction < supabase/tests/p03_auth_grants.sql
  "${psql[@]}" -U supabase_admin --single-transaction < supabase/p05/auth-grants.sql
  "${psql[@]}" -U postgres --single-transaction < supabase/tests/p03_fixtures.sql
  "${psql[@]}" -U postgres --single-transaction < supabase/p05/enable-lab.sql
  # Candidate wrapper is tested only in disposable installations.
  "${psql[@]}" -U postgres < cloud-runtime/session-snapshot-candidate.sql
  if [[ ${2:-} == --mcp ]]; then
    "${psql[@]}" -U postgres --single-transaction < supabase/p06-1/auth-lab.sql
  fi
}
provision_retrieval compose "${1:-}"
"${compose[@]}" up -d rest retrieval
retrieval_port=$("${compose[@]}" port retrieval 3000)
[[ $retrieval_port == 127.0.0.1:* ]]
export P05_REST_URL="http://$retrieval_port"
rest_port=$("${compose[@]}" port rest 3000)
[[ $rest_port == 127.0.0.1:* ]]
args=("$lab/lab.env" "http://$auth_port" "http://$rest_port" "$lab/foreign.env"
  "http://$foreign_port" "${compose[@]}")
if [[ ${1:-} == --mcp ]]; then
  provision_retrieval foreign --mcp
  "${foreign[@]}" up -d retrieval
  foreign_retrieval=$("${foreign[@]}" port retrieval 3000)
  [[ $foreign_retrieval == 127.0.0.1:* ]]
  export P06_FOREIGN_REST_URL="http://$foreign_retrieval"
  python3.12 supabase/tests/p06_1_mcp.py "${args[@]}"
  exit
fi
if [[ -z ${1:-} ]]; then
  python3 supabase/tests/p03_http.py "${args[@]}"
  python3.12 supabase/tests/p04_http.py "${args[@]}"
fi
if [[ ${1:-} != --scale ]]; then
  python3.12 supabase/tests/p05_http.py "${args[@]}"
fi
if [[ -z ${1:-} ]]; then
  psql_lab -U supabase_admin -c 'create database p04_recovery template template0'
  "${compose[@]}" exec -T db pg_dump -h 127.0.0.1 -U supabase_admin -d postgres --format=custom |
    "${compose[@]}" exec -T db pg_restore -h 127.0.0.1 -U supabase_admin -d p04_recovery --exit-on-error
  for pass in 1 2; do
    psql_lab -U postgres -d p04_recovery < supabase/p04/replay.sql > "$lab/clone-$pass"
  done
  cmp "$lab/clone-1" "$lab/clone-2"
  cat "$lab/clone-1"
  printf '%s\n' 'PASS P04 mixed history including P05 canonical fixtures replays twice with P05 installed'
fi
if [[ ${1:-} != --smoke ]]; then
  psql_lab -U postgres --single-transaction < supabase/p05/scale.sql
  psql_lab -U supabase_admin -c 'create extension if not exists pg_buffercache with schema extensions'
  psql_lab -U postgres -c 'vacuum (analyze)'
  python3.12 supabase/tests/p05_benchmark.py "${args[@]}"
fi
