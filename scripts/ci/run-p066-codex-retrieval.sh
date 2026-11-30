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
(umask 022; git worktree add --detach "$checkout" "$ref" >/dev/null)
cd "$checkout"
# Run P06.1 on the accepted migration sequence in the disposable checkout.
# Keep the original runner and test modules unchanged.
cp "$root/scripts/ci/p066-codex-retrieval.py" supabase/tests/_ci_p066_codex_retrieval.py
python3.12 - "$tmp/runner.sh" <<'PY'
from pathlib import Path
import sys

source = Path("supabase/tests/run-p05.sh").read_text()
changes = [
    ('cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."', 'pwd >/dev/null'),
    ('in supabase/migrations/*_p0[12345]_*.sql; do', 'in supabase/migrations/*_p0[12345]_*.sql supabase/migrations/*_p06_*.sql; do'),
    ('python3.12 supabase/tests/p06_1_mcp.py', 'python3.12 supabase/tests/_ci_p066_codex_retrieval.py'),
]
for before, after in changes:
    assert source.count(before) == 1
    source = source.replace(before, after)
Path(sys.argv[1]).write_text(source)
PY
bash -n "$tmp/runner.sh"
bash "$tmp/runner.sh" --mcp
