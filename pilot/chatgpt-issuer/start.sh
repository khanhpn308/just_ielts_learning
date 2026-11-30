#!/usr/bin/env bash
set -euo pipefail
set +x
umask 077
cd -- "$(dirname -- "$0")"
node -e 'if (+process.versions.node.split(".")[0] < 22) process.exit(1)' || { echo 'Node.js 22+ required'; exit 1; }
[[ -f package-lock.json ]] || { echo 'Missing lockfile. Run npm install --package-lock-only --ignore-scripts --no-audit --no-fund in this directory, review and retain the lockfile.'; exit 2; }
[[ -d node_modules/oidc-provider ]] || { echo 'Run npm ci --ignore-scripts --no-audit --no-fund first.'; exit 2; }
if [[ -v IELTS_PILOT_HTTPS_ORIGIN ]]; then
    printf '%s\n' 'Temporary public synthetic pilot: use an independent openssl rand -hex 32 value. Never a real password.'
fi
read -rs -p 'Independent synthetic pilot password: ' IELTS_PILOT_PASSWORD
printf '\n'
export IELTS_PILOT_PASSWORD
exec node issuer.mjs
