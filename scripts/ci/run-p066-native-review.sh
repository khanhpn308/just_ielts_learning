#!/usr/bin/env bash
# Run private native review against disposable P06.5 lab.
# Each run uses its own disposable worktree and original Docker lab setup.
set -euo pipefail
umask 077
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
root=$PWD
ref=$(git rev-parse HEAD)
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
(umask 022; git worktree add --detach "$checkout" "$ref" >/dev/null)
echo "CONTROL_PHASE checkout_done"
cd -- "$checkout"
[[ "$(stat -c %a supabase/p02/init-roles.sql)" == 644 ]]
echo "CONTROL_PHASE mount_permissions_ok"
python3.12 - "$root/tutor/p06-6/integration_native_console.py" <<'PY'
from pathlib import Path
import sys

test_dir = Path("supabase/tests")
source = (test_dir / "run-p06-5.sh").read_text()
marker = "python3.12 supabase/tests/p06_5_submission.py "
if source.count(marker) != 1:
    raise SystemExit("P06.5 runner contract changed")
changes = [
    ('compose=(docker --context default compose -p "$project" --env-file "$lab/lab.env"\n  -f supabase/p02/compose.yaml -f supabase/p03/compose.yaml)', 'compose=(docker --context default compose -p "$project" --env-file "$lab/lab.env"\n  -f supabase/p02/compose.yaml -f supabase/p03/compose.yaml -f supabase/p05/compose.yaml)'),
    ('"${compose[@]}" up -d rest\n', '''echo "CONTROL_PHASE readback_p05_auth_grants"
psql_lab -U supabase_admin --single-transaction < supabase/p05/auth-grants.sql >/dev/null
echo "CONTROL_PHASE readback_p05_enable"
psql_lab -U postgres --single-transaction < supabase/p05/enable-lab.sql >/dev/null
echo "CONTROL_PHASE readback_retrieval_start"
"${compose[@]}" up -d rest retrieval
retrieval=$("${compose[@]}" port retrieval 3000)
[[ $retrieval == 127.0.0.1:* ]]
'''),
    ('export P05_REST_URL="http://$rest"', 'export P05_REST_URL="http://$retrieval"'),
]
for before, after in changes:
    if source.count(before) != 1:
        raise AssertionError('P06.5 runner integration marker changed')
    source = source.replace(before, after, 1)
start = source.index(marker)
end = source.index("\n", start)
while source[end - 1] == "\\":
    end = source.index("\n", end + 1)
call = source[start:end].replace("p06_5_submission.py", "_ci_p066_native.py", 1)
(test_dir / "_ci_p066_native.py").write_bytes(Path(sys.argv[1]).read_bytes())
# Reuse the established clone-only replay procedure, now on the actual
# mixed history created by native review (not an empty or legacy-only DB).
replay_start = source.index('psql_lab -U postgres -At < supabase/p06-5/operational-manifest.sql')
replay_end = source.index('\nrun_upgrade_test', replay_start)
replay = source[replay_start:replay_end]
mixed_gate = '''echo "CONTROL_PHASE lifecycle_mixed_replay"
psql_lab -U postgres -Atc "
 select count(*) filter(where policy_version='session-lifecycle-v1')=3
  and count(*) filter(where policy_version='p03-synthetic-v1')>0
  and count(*) filter(where policy_version='learning-policy-v1')>0
  and count(distinct event_type) filter(where policy_version='session-lifecycle-v1')=3
 from learner_private.learning_events
" | grep -qx t
printf '%s\\n' 'PASS mixed lifecycle, legacy and lexical history is present before replay'
'''
(test_dir / "_ci_p066_native.sh").write_text(source[:start] + call + "\n" + mixed_gate + replay + "\n")
PY
bash -n supabase/tests/_ci_p066_native.sh
echo "CONTROL_PHASE lab_start"
bash supabase/tests/_ci_p066_native.sh
echo "CONTROL_PHASE lab_done"
