#!/usr/bin/env bash
set -euo pipefail
umask 077
export PYTHONDONTWRITEBYTECODE=1
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../../.."
[[ $(docker context inspect default --format '{{.Endpoints.docker.Host}}') == unix:///var/run/docker.sock ]]
unset DOCKER_HOST DOCKER_CONTEXT COMPOSE_FILE COMPOSE_PROJECT_NAME COMPOSE_PROFILES COMPOSE_ENV_FILES
unset P02_DB_PASSWORD P02_AUTH_DB_PASSWORD P02_REST_DB_PASSWORD P02_JWT_SECRET LAB_AUTH_PORT LAB_MCP_PORT
lab=$(mktemp -d)
workspace=supabase/p02-1/p02-1b

# Use lowercase project suffixes regardless of mktemp's alphabet.
lab_id=${lab##*.}
compose() {
  local slot=$1
  shift
  docker --context default compose -p "ielts-p021b-${lab_id,,}-$slot" --env-file "$lab/$slot.env" \
    -f supabase/p02/compose.yaml -f supabase/p02-1/compose.yaml -f "$workspace/compose.yaml" "$@"
}

cleanup() {
  local slot
  for slot in a b; do
    if [[ -f "$lab/$slot.env" ]]; then
      compose "$slot" down --volumes >/dev/null || { echo 'Isolated teardown failed.' >&2; return 1; }
    fi
  done
  rm -rf -- "$lab"
}
trap cleanup EXIT

for slot in a b; do
  auth_port=25421
  mcp_port=25422
  if [[ $slot == b ]]; then auth_port=25423; mcp_port=25424; fi
  python3 - "$auth_port" "$mcp_port" <<'PY' > "$lab/$slot.env"
import secrets
import sys

for key in ("DB_PASSWORD", "AUTH_DB_PASSWORD", "REST_DB_PASSWORD", "JWT_SECRET",
            "LEARNER_A_PASSWORD", "LEARNER_B_PASSWORD"):
    print(f"P02_{key}={secrets.token_hex(32)}")
print(f"LAB_AUTH_PORT={sys.argv[1]}\nLAB_MCP_PORT={sys.argv[2]}")
PY
  compose "$slot" up -d db auth
  python3 supabase/tests/p02_http.py "$lab/$slot.env" provision "$auth_port"
  for migration in supabase/migrations/*_p0[12]_*.sql; do
    compose "$slot" exec -T db psql -h 127.0.0.1 -X -U postgres -d postgres \
      -v ON_ERROR_STOP=1 --single-transaction < "$migration" >/dev/null
  done
  compose "$slot" exec -T db psql -h 127.0.0.1 -X -U supabase_admin -d postgres \
    -v ON_ERROR_STOP=1 --single-transaction < supabase/p02/auth-grants.sql >/dev/null
  compose "$slot" exec -T db psql -h 127.0.0.1 -X -U supabase_admin -d postgres \
    -v ON_ERROR_STOP=1 -c '
      grant select (id, user_id, oauth_client_id, not_after) on auth.sessions to ielts_p02_reader;
      create policy p021b_oauth_session_read on auth.sessions for select to ielts_p02_reader
        using (user_id = (select auth.uid()));' >/dev/null
  compose "$slot" exec -T db psql -h 127.0.0.1 -X -U postgres -d postgres \
    -v ON_ERROR_STOP=1 --single-transaction < supabase/tests/p02_fixtures.sql >/dev/null
  if [[ $slot == b ]]; then
    compose "$slot" exec -T db psql -h 127.0.0.1 -X -U postgres -d postgres \
      -v ON_ERROR_STOP=1 -c "update learner_private.learner_profiles set timezone = 'UTC' where timezone = 'Asia/Ho_Chi_Minh'" >/dev/null
  fi
  compose "$slot" exec -T db psql -h 127.0.0.1 -X -U postgres -d postgres \
    -v ON_ERROR_STOP=1 -v issuer="http://127.0.0.1:$auth_port" -v resource="http://127.0.0.1:$mcp_port/mcp" \
    --single-transaction < "$workspace/authorization.sql" >/dev/null
  compose "$slot" exec -T db psql -h 127.0.0.1 -X -U postgres -d postgres \
    -v ON_ERROR_STOP=1 -Atc "select count(*) from pg_class where relnamespace = 'learner_private'::regnamespace and relforcerowsecurity" |
    grep -qx 18
  compose "$slot" up -d rest gateway
done

python3 "$workspace/test_oauth.py" verify "$lab" "${lab_id,,}"
