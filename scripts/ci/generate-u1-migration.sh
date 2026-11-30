#!/usr/bin/env bash
# Generate a migration filename with the pinned Supabase CLI. No database access.
set -euo pipefail
umask 077
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
unset SUPABASE_ACCESS_TOKEN SUPABASE_DB_PASSWORD SUPABASE_PROJECT_ID
cd "$tmp"
cli=(npm exec --yes --package=supabase@2.79.0 -- supabase)
"${cli[@]}" --version
"${cli[@]}" migration new --help >/dev/null
"${cli[@]}" migration new p06_5_u1_legacy_provenance </dev/null
shopt -s nullglob
files=(supabase/migrations/*_p06_5_u1_legacy_provenance.sql)
[[ ${#files[@]} == 1 ]]
name=${files[0]##*/}
[[ "$name" =~ ^[0-9]{14}_p06_5_u1_legacy_provenance\.sql$ ]]
[[ "$name" > 20261130060000_p06_5_r3_session_activity.sql ]]
printf 'PASS migration scaffold generated locally without database access\n'
printf 'migration_file\t%s\n' "$name"
