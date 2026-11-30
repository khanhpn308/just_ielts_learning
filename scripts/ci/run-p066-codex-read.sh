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
# Use the original P02 synthetic fixture, without changing protected files.
bash supabase/tests/run-p02.sh --codex > "$tmp/p02.log" 2>&1 || {
  printf '%s\n' 'P066_CODEX_READ_FIXTURE_FAILED'
  exit 1
}
for check in \
  'Codex discovery exposes exactly the three read tools' \
  'Codex authenticated learner A profile' \
  'Codex authenticated learner A receipt' \
  'Codex cross-owner receipt hidden' \
  'Codex administrative operation denied'; do
  grep -Fq "PASS $check" "$tmp/p02.log"
  printf 'PASS %s\n' "$check"
done
printf '%s\n' 'PASS synthetic P02 read fixture completed'
