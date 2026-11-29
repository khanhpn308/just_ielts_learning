#!/usr/bin/env bash
set -euo pipefail
umask 077
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."

operation=${1:-status}
case "$operation" in
  start|status|diagnose|test-upstream-outage|restart-gateway|logs|down) ;;
  *) echo 'Usage: pilot.sh [start|status|diagnose|test-upstream-outage|restart-gateway|logs|down]' >&2; exit 2 ;;
esac
if [[ $(stat -f -c %T /dev/shm) != tmpfs ]] ||
   [[ $(docker context inspect default --format '{{.Endpoints.docker.Host}}') != unix:///var/run/docker.sock ]]; then
  echo 'The pilot requires local Docker and /dev/shm on tmpfs.' >&2
  exit 2
fi

unset DOCKER_HOST DOCKER_CONTEXT COMPOSE_FILE COMPOSE_PROJECT_NAME COMPOSE_PROFILES COMPOSE_ENV_FILES
unset P02_DB_PASSWORD P02_AUTH_DB_PASSWORD P02_REST_DB_PASSWORD P02_JWT_SECRET
state="/dev/shm/ielts-p021-$UID"
mkdir -m 700 -- "$state" 2>/dev/null || [[ -d "$state" && ! -L "$state" ]]
[[ $(stat -c '%u:%a' "$state") == "$UID:700" ]]
exec 9>"$state/lock"
flock -n 9 || { echo 'Another P02.1 pilot command is running.' >&2; exit 2; }

credentials="$state/lab.env"
compose=(docker --context default compose -p ielts-p02-1 --env-file "$credentials"
         -f supabase/p02/compose.yaml -f supabase/p02-1/compose.yaml)

cleanup() {
  "${compose[@]}" down || return
  rm -f -- "$credentials" "$state/secret-canaries.txt" "$state/ready"
}

psql_local() {
  "${compose[@]}" exec -T db psql -h 127.0.0.1 -X -d postgres -v ON_ERROR_STOP=1 --single-transaction "$@"
}

case "$operation" in
  start)
    if [[ -e "$credentials" ]] ||
       [[ -n $(docker --context default ps -aq --filter label=com.docker.compose.project=ielts-p02-1) ]]; then
      echo 'Pilot resources already exist. Check status or run down before a fresh start.' >&2
      exit 2
    fi
    # The regression runner uses the same loopback ports. Never provision against it.
    if [[ -n $(docker --context default ps -aq --filter label=com.docker.compose.project=ielts-p02) ]] ||
       [[ -n $(ss -H -ltn '( sport = :55421 or sport = :55422 )') ]]; then
      echo 'The P02 regression project or the required loopback ports are busy.' >&2
      exit 2
    fi
    python3 - <<'PY' > "$credentials"
import secrets

for key in ("DB_PASSWORD", "AUTH_DB_PASSWORD", "REST_DB_PASSWORD", "JWT_SECRET",
            "LEARNER_A_PASSWORD", "LEARNER_B_PASSWORD"):
    print(f"P02_{key}={secrets.token_hex(32)}")
PY
    trap 'result=$?; if ((result != 0)); then cleanup; fi' EXIT
    "${compose[@]}" up -d db auth
    python3 supabase/tests/p02_http.py "$credentials" provision
    rm -f -- "$state/secret-canaries.txt"
    for migration in supabase/migrations/*_p0[12]_*.sql; do
      printf 'Applying %s\n' "${migration##*/}"
      psql_local -U postgres < "$migration" >/dev/null
    done
    psql_local -U supabase_admin < supabase/p02/auth-grants.sql >/dev/null
    psql_local -U postgres < supabase/tests/p02_fixtures.sql >/dev/null
    "${compose[@]}" up -d rest gateway
    python3 supabase/p02-1/diagnose.py "$credentials" ready
    touch "$state/ready"
    ;;
  status)
    if [[ -f "$credentials" ]]; then
      "${compose[@]}" ps --all --format '{{.Service}} {{.State}} {{.Health}} {{.Ports}}'
      python3 supabase/p02-1/diagnose.py "$credentials" ready
    else
      echo 'No active P02.1 pilot credentials.'
      docker --context default ps -a --filter label=com.docker.compose.project=ielts-p02-1 \
        --format '{{.Names}} {{.Status}}'
    fi
    ;;
  diagnose)
    [[ -f "$state/ready" ]] || { echo 'Start the pilot first.' >&2; exit 2; }
    python3 supabase/p02-1/diagnose.py "$credentials" test
    ;;
  test-upstream-outage)
    [[ -f "$state/ready" ]] || { echo 'Start the pilot first.' >&2; exit 2; }
    trap '"${compose[@]}" up -d rest' EXIT
    "${compose[@]}" stop rest
    python3 supabase/p02-1/diagnose.py "$credentials" outage
    ;;
  restart-gateway)
    [[ -f "$state/ready" ]] || { echo 'Start the pilot first.' >&2; exit 2; }
    "${compose[@]}" restart gateway
    python3 supabase/p02-1/diagnose.py "$credentials" ready
    ;;
  logs)
    [[ -f "$credentials" ]] || { echo 'Start the pilot first.' >&2; exit 2; }
    for service in db auth rest gateway; do
      count=$("${compose[@]}" logs --no-color --tail 100 "$service" | wc -l)
      printf '%s recent log lines: %s\n' "$service" "$count"
    done
    ;;
  down)
    if [[ -f "$credentials" ]]; then
      cleanup
    elif [[ -n $(docker --context default ps -aq --filter label=com.docker.compose.project=ielts-p02-1) ]]; then
      # After WSL stops, tmpfs disappears. Compose only needs values to parse down.
      P02_DB_PASSWORD=unused P02_AUTH_DB_PASSWORD=unused P02_REST_DB_PASSWORD=unused P02_JWT_SECRET=unused \
        docker --context default compose -p ielts-p02-1 --env-file /dev/null \
        -f supabase/p02/compose.yaml -f supabase/p02-1/compose.yaml down
      rm -f -- "$state/secret-canaries.txt" "$state/ready"
    fi
    ;;
esac
