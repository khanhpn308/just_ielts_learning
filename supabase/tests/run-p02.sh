#!/usr/bin/env bash
set -euo pipefail
umask 077
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
local_dir=supabase/p02/.local
mkdir -p "$local_dir"
chmod 700 "$local_dir"
if [[ ! -e "$local_dir/lab.env" ]]; then
  python3 - <<'PY' > "$local_dir/lab.env"
import secrets

for key in ("DB_PASSWORD", "AUTH_DB_PASSWORD", "REST_DB_PASSWORD", "JWT_SECRET",
            "LEARNER_A_PASSWORD", "LEARNER_B_PASSWORD"):
    print(f"P02_{key}={secrets.token_hex(32)}")
PY
fi
unset COMPOSE_PROJECT_NAME COMPOSE_FILE
unset P02_DB_PASSWORD P02_AUTH_DB_PASSWORD P02_REST_DB_PASSWORD P02_JWT_SECRET
compose=(docker compose -p ielts-p02 --env-file "$local_dir/lab.env" -f supabase/p02/compose.yaml)

if [[ "${1:-}" == "--down" ]]; then
  "${compose[@]}" down
  exit
fi
if [[ -n "${1:-}" && "$1" != "--codex" ]]; then
  echo 'Usage: run-p02.sh [--codex|--down]' >&2
  exit 2
fi
if [[ -n "$("${compose[@]}" ps --all --quiet)" ]]; then
  echo 'The isolated P02 services already exist. Use run-p02.sh --down before a fresh run.' >&2
  exit 2
fi
cleanup() {
  "${compose[@]}" logs --no-color > "$local_dir/containers.log"
  "${compose[@]}" down >/dev/null
}
trap cleanup EXIT
"${compose[@]}" up -d db auth

psql_lab() {
  "${compose[@]}" exec -T db psql -h 127.0.0.1 -X -d postgres -v ON_ERROR_STOP=1 "$@"
}

python3 supabase/tests/p02_http.py "$local_dir/lab.env" provision
psql_lab -U postgres -c 'select version(), current_user'
psql_lab -U postgres -c '
  create schema supabase_migrations;
  revoke all on schema supabase_migrations from public;
  create table supabase_migrations.schema_migrations (version text primary key, name text not null, sha256 text not null);'
for migration in supabase/migrations/*_p0[12]_*.sql; do
  file=${migration##*/}
  version=${file%%_*}
  name=${file#*_}
  digest=$(sha256sum "$migration" | cut -d ' ' -f 1)
  printf 'Applying %s\n' "$file"
  {
    cat "$migration"
    printf "\ninsert into supabase_migrations.schema_migrations values (\047%s\047, \047%s\047, \047%s\047);\n" "$version" "${name%.sql}" "$digest"
  } | psql_lab -U postgres --single-transaction
done
psql_lab -U postgres -c 'table supabase_migrations.schema_migrations'
psql_lab -U supabase_admin --single-transaction < supabase/p02/auth-grants.sql
psql_lab -U postgres --single-transaction < supabase/tests/p02_fixtures.sql
psql_lab -U postgres -P pager=off < supabase/tests/p02_catalog.sql | tee "$local_dir/catalog.log"
psql_lab -U supabase_admin < supabase/tests/p02_rls.sql

"${compose[@]}" up -d rest gateway
"${compose[@]}" ps --format '{{.Service}} {{.Ports}}'
python3 supabase/tests/p02_http.py "$local_dir/lab.env" ports
"${compose[@]}" exec -T gateway python - /dev/null internal < supabase/tests/p02_http.py
python3 supabase/tests/p02_http.py "$local_dir/lab.env" "${1:---http}"
"${compose[@]}" logs --no-color > "$local_dir/containers.log"
python3 supabase/tests/p02_http.py "$local_dir/lab.env" logs

# Capture tested images separately from credentials.
"${compose[@]}" images --format json > "$local_dir/images.json"
