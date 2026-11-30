#!/usr/bin/env bash
# Apply the entire committed P06 migration set in disposable predecessor labs.
# Never edit predecessor scripts or enable R3's executor in these tests.
set -euo pipefail
umask 077
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
suite=${1:-}
case "$suite" in p062|p063|p064) ;; *) exit 2 ;; esac
temporary=$(mktemp)
trap 'rm -f -- "$temporary"' EXIT
python3.12 - "$suite" "$temporary" <<'PY'
from pathlib import Path
import sys

suite, target = sys.argv[1:]
configs = {
    "p062": ("run-p05.sh", 'cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."', ""),
    "p063": ("run-p06-3.sh", 'cd -- "$(dirname -- "$0")/../.."', " supabase/migrations/*_p06_3_evidence.sql"),
    "p064": ("run-p06-4.sh", 'cd -- "$(dirname -- "$0")/../.."', " supabase/migrations/*_p06_3_evidence.sql supabase/migrations/*_p06_4_save_authorization.sql"),
}
name, cd_line, previous = configs[suite]
source = (Path("supabase/tests") / name).read_text()
loop = "in supabase/migrations/*_p0[12345]_*.sql" + previous + "; do"
for token in (cd_line, loop):
    if source.count(token) != 1:
        raise SystemExit("Predecessor runner contract changed; review integration adapter")
r3 = Path("supabase/migrations/20261130060000_p06_5_r3_session_activity.sql")
if not r3.is_file():
    raise SystemExit("R3 migration missing")
source = source.replace(cd_line, "pwd >/dev/null")
source = source.replace(loop, "in supabase/migrations/*_p0[12345]_*.sql supabase/migrations/*_p06_*.sql; do")
Path(target).write_text(source)
PY
bash -n "$temporary"
if [[ "$suite" == p062 ]]; then
  P06_TUTOR=1 bash "$temporary" --mcp
else
  bash "$temporary"
fi
