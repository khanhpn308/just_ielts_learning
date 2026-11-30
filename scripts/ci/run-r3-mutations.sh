#!/usr/bin/env bash
# Isolate one R3 SQL mutation per disposable synthetic lab.
# Each run uses its own disposable worktree and original Docker lab setup.
set -euo pipefail
umask 077
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
root=$PWD
mode=${1:-}
scenario=${2:-standard}
case "$scenario:$mode" in
  standard:*|closure-fault:baseline|closure-fault:m3) ;;
  *) exit 2 ;;
esac
case "$mode" in
  baseline|m1|m2|m3) ref=c71aed1ab9731ba5dbbce919eee270ea88bdbd38 ;;
  *) echo 'Usage: run-r3-mutations.sh {baseline|m1|m2|m3}' >&2; exit 2 ;;
esac
tmp=$(mktemp -d)
checkout="$tmp/checkout"
cleanup() {
  if [[ -d "$checkout" ]]; then
    git -C "$root" worktree remove --force "$checkout" || true
  fi
  rm -rf -- "$tmp"
}
trap cleanup EXIT
echo "CONTROL_PHASE checkout_start"
# Keep normal checkout readability for Docker bind-mounted fixtures.
# The temporary parent remains private; logs and credentials use umask 077.
(umask 022; git worktree add --detach "$checkout" "$ref" >/dev/null)
echo "CONTROL_PHASE checkout_done"
[[ "$(git -C "$checkout" rev-parse HEAD)" == "$ref" ]]
cd -- "$checkout"
[[ "$(stat -c %a supabase/p02/init-roles.sql)" == 644 ]]
echo "CONTROL_PHASE mount_permissions_ok"
export R3_MUTATION_MODE="$mode"
python3.12 "$root/scripts/ci/r3-mutate.py" "$mode"

# Retain the exact historical runner's setup and cleanup, replacing only
# the full scenario invocation and subsequent replay/upgrade phases.
test_script=r3-mutation-checks.py
if [[ "$scenario" == closure-fault ]]; then test_script=r3-m3-fault.py; fi
python3.12 - "$root/scripts/ci/$test_script" <<'PY'
from pathlib import Path
import sys

test_dir = Path("supabase/tests")
source = (test_dir / "run-p06-5.sh").read_text()
marker = "python3.12 supabase/tests/p06_5_submission.py "
if source.count(marker) != 1:
    raise SystemExit("P06.5 runner contract changed")
start = source.index(marker)
end = source.index("\n", start)
while source[end - 1] == "\\":
    end = source.index("\n", end + 1)
call = source[start:end].replace("p06_5_submission.py", "_ci_r3_mutations.py", 1)
(test_dir / "_ci_r3_mutations.py").write_bytes(Path(sys.argv[1]).read_bytes())
(test_dir / "_ci_r3_mutations.sh").write_text(source[:start] + call + "\n")
PY
bash -n supabase/tests/_ci_r3_mutations.sh
echo "CONTROL_PHASE lab_start"
bash supabase/tests/_ci_r3_mutations.sh
echo "CONTROL_PHASE lab_done"
