#!/usr/bin/env bash
# P06.6C transport read qualification only. Disposable GitHub runner required.
set -euo pipefail
umask 077
[[ "$GITHUB_ACTIONS" == true && "$RUNNER_ENVIRONMENT" == github-hosted ]]
cd -- "$(dirname -- "$0")/../.."
root=$PWD
ref=$(git rev-parse HEAD)
[[ "$ref" == "$GITHUB_SHA" ]]
[[ "$(docker context inspect default --format '{{.Endpoints.docker.Host}}')" == unix:///var/run/docker.sock ]]
unset DOCKER_HOST DOCKER_CONTEXT COMPOSE_PROJECT_NAME COMPOSE_FILE COMPOSE_PROFILES COMPOSE_ENV_FILES
unset OPENAI_API_KEY CODEX_API_KEY CHATGPT_ACCESS_TOKEN
tmp=$(mktemp -d)
checkout="$tmp/checkout"
cleanup() {
  if [[ -d "$checkout" ]]; then
    git -C "$root" worktree remove --force "$checkout" || true
  fi
  rm -rf -- "$tmp"
}
trap cleanup EXIT
mkdir "$tmp/client" "$tmp/home"
export HOME="$tmp/home" CODEX_HOME="$tmp/home/codex" NPM_CONFIG_USERCONFIG=/dev/null
npm install --prefix "$tmp/client" --ignore-scripts --no-audit --no-fund --save-exact @openai/codex@0.172.0 >/dev/null
export PATH="$tmp/client/node_modules/.bin:$PATH"
[[ "$(codex --version)" == "codex-cli 0.172.0" ]]
printf '%s\n' 'PASS pinned Codex CLI 0.172.0'
# Gemini is pinned to a published stable release, not a floating tag.
npm install --prefix "$tmp/client" --ignore-scripts --no-audit --no-fund --save-exact @google/gemini-cli@0.71.1 @google/gemini-cli-core@0.71.1 >/dev/null
[[ "$(gemini --version)" == "0.71.1" ]]
printf '%s\n' 'PASS pinned Gemini CLI 0.71.1'
cp "$root/scripts/ci/p066_gemini_core_probe.mjs" "$tmp/client/probe.mjs"
export P066_GEMINI_PROBE="$tmp/client/probe.mjs"
(umask 022; git worktree add --detach "$checkout" "$ref" >/dev/null)
cd "$checkout"
python3.12 - "$root/tutor/p06-6/integration_gemini_readback.py" <<'PY'
from pathlib import Path
import sys

test_dir = Path("supabase/tests")
source = (test_dir / "run-p06-5.sh").read_text()
marker = "python3.12 supabase/tests/p06_5_submission.py "
if source.count(marker) != 1:
    raise SystemExit("P06.5 runner contract changed")
changes = [
    ('-f supabase/p02/compose.yaml -f supabase/p03/compose.yaml)', '-f supabase/p02/compose.yaml -f supabase/p03/compose.yaml -f supabase/p05/compose.yaml)'),
    ('"${compose[@]}" up -d rest\n', '''echo "CONTROL_PHASE readback_p05_auth_grants"
psql_lab -U supabase_admin --single-transaction < supabase/p05/auth-grants.sql >/dev/null
echo "CONTROL_PHASE readback_p05_enable"
psql_lab -U postgres --single-transaction < supabase/p05/enable-lab.sql >/dev/null
echo "CONTROL_PHASE readback_p061_auth"
psql_lab -U postgres --single-transaction < supabase/p06-1/auth-lab.sql >/dev/null
echo "CONTROL_PHASE readback_retrieval_start"
"${compose[@]}" up -d rest retrieval
retrieval=$("${compose[@]}" port retrieval 3000)
[[ $retrieval == 127.0.0.1:* ]]
'''),
    ('export P05_REST_URL="http://$rest"', 'export P05_REST_URL="http://$retrieval"'),
]
for before, after in changes:
    assert before in source
    source = source.replace(before, after)
start = source.index(marker)
end = source.index("\n", start)
while source[end - 1] == "\\":
    end = source.index("\n", end + 1)
call = source[start:end].replace("p06_5_submission.py", "_ci_p066_readback.py", 1)
call = 'echo "CONTROL_PHASE readback_python_start"\n' + call
(test_dir / "_ci_p066_readback.py").write_bytes(Path(sys.argv[1]).read_bytes())
(test_dir / "_ci_p066_readback.sh").write_text(source[:start] + call + "\n")
PY
bash -n supabase/tests/_ci_p066_readback.sh
echo "CONTROL_PHASE lab_start"
bash supabase/tests/_ci_p066_readback.sh
echo "CONTROL_PHASE lab_done"
