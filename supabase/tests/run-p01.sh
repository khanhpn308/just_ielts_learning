#!/usr/bin/env bash
set -euo pipefail

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
image='postgres:17-alpine@sha256:f9cf3e1f0066f0eb0c48707d864f0ac5941e9ff454a072077d97a4d278d07d73'
container=$(docker run --detach --rm --network none --tmpfs /var/lib/postgresql/data   -e POSTGRES_HOST_AUTH_METHOD=trust "$image")
trap 'docker stop "$container" >/dev/null' EXIT

psql_local() {
  docker exec -i "$container" psql -X -U postgres -v ON_ERROR_STOP=1 "$@"
}

# Wait for the final server. The image uses a socket-only temporary server during init.
for ((attempt = 0; attempt < 60; attempt++)); do
  if docker exec "$container" pg_isready -h 127.0.0.1 -U postgres >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

psql_local -c 'select version()'
psql_local --single-transaction < "$root/supabase/tests/p01_auth_stub.sql"
for migration in "$root"/supabase/migrations/*_p01_*.sql; do
  printf 'Applying %s\n' "${migration##*/}"
  psql_local --single-transaction < "$migration"
done
psql_local --single-transaction < "$root/supabase/tests/p01_constraints.sql"
{
  cat "$root/supabase/tests/p01_queries.sql"
  cat <<'SQL'
EXPLAIN (ANALYZE, BUFFERS, TIMING OFF)
EXECUTE p01_due('00000000-0000-4000-8000-000000000001', '2026-11-30', '-infinity', '', 10);
EXPLAIN (ANALYZE, BUFFERS, TIMING OFF)
EXECUTE p01_summary('00000000-0000-4000-8000-000000000001', '2026-11-01', '2026-12-01');
SQL
} | psql_local
python3 "$root/supabase/tests/validate_p01_schemas.py"
