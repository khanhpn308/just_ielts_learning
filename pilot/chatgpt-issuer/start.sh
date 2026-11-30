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
if [[ "${IELTS_HOSTED_READ:-}" == 1 ]]; then
    printf '%s\n' 'Single synthetic Supabase learner only. Credentials stay in this WSL process; no service-role keys.'
    read -rs -p 'Supabase publishable key: ' IELTS_HOSTED_KEY
    printf '\n'
    read -rs -p 'Synthetic Supabase Auth password: ' IELTS_HOSTED_PASSWORD
    printf '\n'
    export IELTS_HOSTED_KEY IELTS_HOSTED_PASSWORD
fi
exec node issuer.mjs
