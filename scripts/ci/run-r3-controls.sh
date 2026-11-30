#!/usr/bin/env bash
# Compare the two known recovery defects on immutable R2 and R3 checkpoints.
# Each run uses its own disposable worktree and original Docker lab setup.
set -euo pipefail
umask 077
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
root=$PWD
mode=${1:-}
case "$mode" in
  baseline|upgrade-provenance|upgrade-fix-open|upgrade-fix-closed) ref=a03043248de3073c981e0fd3fc97d06497514f4d ;;
  fixed) ref=c71aed1ab9731ba5dbbce919eee270ea88bdbd38 ;;
  *) echo 'Usage: run-r3-controls.sh {baseline|fixed|upgrade-provenance}' >&2; exit 2 ;;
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
export R3_CONTROL_MODE="$mode"
# Retain the exact historical runner's setup and cleanup, replacing only
# the full scenario invocation and subsequent replay/upgrade phases.
test_script=r3-controls.py
if [[ "$mode" == upgrade-provenance || "$mode" == upgrade-fix-open || "$mode" == upgrade-fix-closed ]]; then
  test_script=r3-upgrade-provenance.py
  if [[ "$mode" != upgrade-provenance ]]; then
    test_script=r3-u1-fix.py
    cp "$root/supabase/migrations/20261130105056_p06_5_u1_legacy_provenance.sql" supabase/tests/_ci_u1_fix.sql
  fi
  r3=c71aed1ab9731ba5dbbce919eee270ea88bdbd38
  git -C "$root" show "$r3:supabase/migrations/20261130060000_p06_5_r3_session_activity.sql" > supabase/tests/_ci_u1_r3.sql
  git -C "$root" show "$r3:tutor/p06-5/submission.py" > supabase/tests/_ci_u1_r3_submission.py
fi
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
call = source[start:end].replace("p06_5_submission.py", "_ci_r3_controls.py", 1)
(test_dir / "_ci_r3_controls.py").write_bytes(Path(sys.argv[1]).read_bytes())
(test_dir / "_ci_r3_controls.sh").write_text(source[:start] + call + "\n")
PY
bash -n supabase/tests/_ci_r3_controls.sh
echo "CONTROL_PHASE lab_start"
bash supabase/tests/_ci_r3_controls.sh
echo "CONTROL_PHASE lab_done"
