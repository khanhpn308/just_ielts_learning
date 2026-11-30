#!/usr/bin/env bash
# Reuse the protected P05 runner without modifying historical artifacts.
set -euo pipefail
umask 077
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
temporary=$(mktemp)
trap 'rm -f -- "$temporary"' EXIT
python3.12 - "$temporary" <<'PY'
from pathlib import Path
import sys

source = Path("supabase/tests/run-p05.sh").read_text()
old_cd = 'cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."'
old_migrations = 'in supabase/migrations/*_p0[12345]_*.sql; do'
scale_boundary = 'if [[ ${1:-} != --smoke ]]; then'
for token in (old_cd, old_migrations, scale_boundary):
    if source.count(token) != 1:
        raise SystemExit("P05 runner contract changed; review the CI history adapter")
migrations = sorted(Path("supabase/migrations").glob("*_p06_*.sql"))
if not migrations:
    raise SystemExit("No P06 migrations found")
for phase in ("p06_3", "p06_4", "p06_5"):
    if not any(f"_{phase}_" in p.name for p in migrations):
        raise SystemExit(f"Missing required {phase} migration")
source = source.replace(old_cd, 'pwd >/dev/null')
source = source.replace(old_migrations, 'in supabase/migrations/*_p0[12345]_*.sql supabase/migrations/*_p06_*.sql; do')
Path(sys.argv[1]).write_text(source.split(scale_boundary, 1)[0])
PY
bash -n "$temporary"
bash "$temporary"
