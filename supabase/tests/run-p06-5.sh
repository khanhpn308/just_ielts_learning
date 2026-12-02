#!/usr/bin/env bash
set -euo pipefail
umask 077
cd -- "$(dirname -- "$0")/../.."
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=tutor/p06-5:tutor/p06-4:tutor/p06-3:tutor/p06-2:supabase/p04:supabase/p06-1:supabase/p02
[[ $(docker context inspect default --format '{{.Endpoints.docker.Host}}') == unix:///var/run/docker.sock ]]
unset DOCKER_HOST DOCKER_CONTEXT COMPOSE_PROJECT_NAME COMPOSE_FILE COMPOSE_PROFILES COMPOSE_ENV_FILES
unset P02_DB_PASSWORD P02_AUTH_DB_PASSWORD P02_REST_DB_PASSWORD P02_JWT_SECRET

mode="all"
case "${1:-}" in
  "") ;;
  --upgrade-only) mode="upgrade" ;;
  *) printf 'Usage: %s [--upgrade-only]\n' "$0" >&2; exit 2 ;;
esac

lab=$(mktemp -d)
project="ielts-p065-$(basename "$lab" | cut -d. -f2 | tr '[:upper:]' '[:lower:]')"
compose=(docker --context default compose -p "$project" --env-file "$lab/lab.env"
  -f supabase/p02/compose.yaml -f supabase/p03/compose.yaml)
upgrade_compose=(docker --context default compose -p "${project}-upgrade" --env-file "$lab/lab.env"
  -f supabase/p02/compose.yaml -f supabase/p03/compose.yaml)
main_started=0
upgrade_started=0
cleanup() {
  if [[ $upgrade_started -eq 1 ]]; then
    "${upgrade_compose[@]}" down --volumes >/dev/null || true
  fi
  if [[ $main_started -eq 1 ]]; then
    "${compose[@]}" down --volumes >/dev/null || true
  fi
  rm -rf -- "$lab"
}
trap cleanup EXIT
python3.12 - <<'PY' > "$lab/lab.env"
import secrets

for key in ("DB_PASSWORD", "AUTH_DB_PASSWORD", "REST_DB_PASSWORD", "JWT_SECRET",
            "LEARNER_A_PASSWORD", "LEARNER_B_PASSWORD", "EVIDENCE_A_PASSWORD", "EVIDENCE_B_PASSWORD", "SAVE_PASSWORD", "SETTINGS_PASSWORD"):
    print(f"P02_{key}={secrets.token_hex(32)}")
PY

run_upgrade_test() {
  # Verify R2 -> R3 additive migration upgrade in an isolated PostgreSQL cluster.
  upgrade_started=1
  "${upgrade_compose[@]}" up -d db auth
  upgrade_auth=$("${upgrade_compose[@]}" port auth 9999)
  [[ $upgrade_auth == 127.0.0.1:* ]]
  python3 supabase/tests/p02_http.py "$lab/lab.env" provision "${upgrade_auth##*:}" >/dev/null
  psql_upgrade() {
    "${upgrade_compose[@]}" exec -T db psql -h 127.0.0.1 -X -d postgres -v ON_ERROR_STOP=1 "$@"
  }
  for migration in supabase/migrations/*_p0[12345]_*.sql supabase/migrations/*_p06_3_evidence.sql supabase/migrations/*_p06_4_save_authorization.sql supabase/migrations/20261130034706_p06_5_durable_submission.sql; do
    psql_upgrade -U postgres --single-transaction < "$migration" >/dev/null
  done
  psql_upgrade -U postgres <<'SQL' >/dev/null
do $$
declare
  u_owner uuid;
  u_inst uuid := '22222222-2222-4222-8222-222222222222';
  u_sess uuid := '33333333-3333-4333-8333-333333333333';
  u_grant uuid := '44444444-4444-4444-8444-444444444444';
  u_act uuid := '55555555-5555-4555-8555-555555555555';
  u_obs uuid := '66666666-6666-4666-8666-666666666666';
  u_stop uuid := '77777777-7777-4777-8777-777777777777';
  u_batch uuid := '88888888-8888-4888-8888-888888888888';
begin
  select id into u_owner from auth.users order by id limit 1;
  insert into learner_private.learner_profiles (learner_id, timezone) values (u_owner, 'Asia/Ho_Chi_Minh');
  insert into ielts_p063_private.contexts values ('postgres', u_inst, u_owner, u_sess, 'Asia/Ho_Chi_Minh');
  insert into ielts_p064_private.enrollments values (u_owner, u_inst, 'https://example.invalid', 'codex', 'postgres', 'settings_unused');
  insert into ielts_p065_private.lab_owners values (u_owner, u_inst);
  insert into ielts_p064_private.grants values (
    u_owner, u_grant,
    jsonb_build_object('installation_id', u_inst, 'owner_id', u_owner, 'resource', 'https://example.invalid', 'client', 'codex', 'auth_session_id', '99999999-9999-4999-8999-999999999999', 'jwt_expiry', 9999999999),
    jsonb_build_object('id', u_grant, 'kind', 'session_end'),
    jsonb_build_object('id', u_grant, 'decision', 'approved', 'proposal_digest', repeat('a', 64)),
    jsonb_build_object('mode', 'session_end', 'session_id', u_sess, 'installation_id', u_inst, 'batches', jsonb_build_array(jsonb_build_object('digest', repeat('b', 64), 'policy', 'p03-synthetic-v1', 'document', jsonb_build_object('batch_id', u_batch, 'events', '[]'::jsonb)))),
    repeat('a', 64), clock_timestamp(), clock_timestamp() + interval '1 hour', null
  );
  insert into ielts_p065_private.manifests (learner_id, manifest_id, session_id) values (u_owner, u_grant, u_sess);
  insert into ielts_p065_private.activity_fences (learner_id, installation_id, session_id, manifest_id, action_id, kind)
    values (u_owner, u_inst, u_sess, u_grant, u_act, 'begin_reading');
  insert into ielts_p065_private.observed values (u_owner, u_inst, u_sess, u_obs, clock_timestamp() - interval '1 second', 'submit');
  insert into ielts_p065_private.stops values (u_owner, u_inst, u_sess, u_stop);
end
$$;
SQL
  psql_upgrade -U postgres --single-transaction < supabase/migrations/20261130060000_p06_5_r3_session_activity.sql >/dev/null
  psql_upgrade -U postgres --single-transaction < supabase/migrations/20261130105056_p06_5_u1_legacy_provenance.sql >/dev/null
  psql_upgrade -U supabase_admin -Atc "
    select count(*) = 1 from ielts_p065_private.manifests
    where (select count(*) from ielts_p065_private.activity_fences where reconciled_at is null) = 1
      and (select count(*) from ielts_p065_private.observed) = 1
      and (select count(*) from ielts_p065_private.stops) = 1
      and (select count(*) from ielts_p065_private.session_activities where state in ('COORDINATED','CAPTURED')) = 2
      and jsonb_array_length(ielts_p065_private.open_activities(
        (select learner_id from ielts_p065_private.lab_owners limit 1),
        '22222222-2222-4222-8222-222222222222'::uuid,
        '33333333-3333-4333-8333-333333333333'::uuid,
        '[]'::jsonb)) = 2
  " | grep -qx t
  printf '%s\n' 'PASS R2 to R3 upgrade preserved fences, grants, pending observations and stop records'
}

if [[ $mode == "upgrade" ]]; then
  run_upgrade_test
  exit 0
fi

main_started=1
"${compose[@]}" up -d db auth
auth=$("${compose[@]}" port auth 9999)
[[ $auth == 127.0.0.1:* ]]
python3 supabase/tests/p02_http.py "$lab/lab.env" provision "${auth##*:}"
psql_lab() {
  "${compose[@]}" exec -T db psql -h 127.0.0.1 -X -d postgres -v ON_ERROR_STOP=1 "$@"
}
psql_lab -U postgres -Atc 'select version()'
for migration in supabase/migrations/*_p0[12345]_*.sql supabase/migrations/*_p06_3_evidence.sql supabase/migrations/*_p06_4_save_authorization.sql supabase/migrations/*_p06_5_*.sql; do
  psql_lab -U postgres --single-transaction < "$migration" >/dev/null
done
psql_lab -U postgres --single-transaction < cloud-runtime/atomic-save-candidate.sql >/dev/null
psql_lab -U postgres -Atc "
  select not has_schema_privilege(
    'authenticated',
    'ielts_p065_private',
    'usage')
    and not exists (select from ielts_p065_private.lab_owners)
    and not exists (select from pg_roles where rolname = 'ielts_p065_executor'
      and (rolcanlogin or rolbypassrls or rolsuper))
    and not exists (select from pg_class c join pg_namespace n on c.relnamespace=n.oid
      where n.nspname='ielts_p065_private' and c.relkind='r'
        and (not c.relrowsecurity or not c.relforcerowsecurity))
    and exists (select from pg_policy where polname='p064_no_synthetic_bypass' and not polpermissive)
    and not has_function_privilege('authenticated','ielts_p065_private.request_v1(jsonb,text,jsonb)','execute')
    and not has_function_privilege('anon','ielts_p065_private.request_v1(jsonb,text,jsonb)','execute')
    and not has_function_privilege('service_role','ielts_p065_private.request_v1(jsonb,text,jsonb)','execute')
    and not has_function_privilege('anon','ielts_p065_private.execute_atomic_v1(jsonb,jsonb)','execute')
    and not has_function_privilege('authenticated','ielts_p065_private.execute_atomic_v1(jsonb,jsonb)','execute')
    and not has_function_privilege('service_role','ielts_p065_private.execute_atomic_v1(jsonb,jsonb)','execute')
" | grep -qx t
printf '%s\n' 'PASS default migration has no enabled durable executor'
psql_lab -U supabase_admin --single-transaction < supabase/p02/auth-grants.sql >/dev/null
psql_lab -U supabase_admin --single-transaction < supabase/tests/p03_auth_grants.sql >/dev/null
psql_lab -U supabase_admin --single-transaction < supabase/p06-3/auth-lab.sql >/dev/null
psql_lab -U supabase_admin --single-transaction < supabase/p06-4/auth-lab.sql >/dev/null
psql_lab -U supabase_admin --single-transaction < supabase/p06-5/auth-lab.sql >/dev/null
psql_lab -U postgres --single-transaction < supabase/tests/p03_fixtures.sql >/dev/null
"${compose[@]}" up -d rest
rest=$("${compose[@]}" port rest 3000)
[[ $rest == 127.0.0.1:* ]]
export P02_AUTH_URL="http://$auth" P02_REST_URL="http://$rest" P02_ISSUER=http://p03-synthetic.invalid/auth
export P05_REST_URL="http://$rest"
python3.12 supabase/tests/p06_5_submission.py "$lab/lab.env" "$P02_AUTH_URL" "$P02_REST_URL" \
  "$lab/lab.env" "$P02_AUTH_URL" "${compose[@]}"
python3.12 supabase/tests/p06_5_challenge.py "$lab/lab.env" "$P02_AUTH_URL" "$P02_REST_URL" \
  "$lab/lab.env" "$P02_AUTH_URL" "${compose[@]}"

psql_lab -U postgres -At < supabase/p06-5/operational-manifest.sql > "$lab/operational-original"
psql_lab -U supabase_admin -c 'create database p065_recovery template template0' >/dev/null
"${compose[@]}" exec -T db pg_dump -h 127.0.0.1 -U supabase_admin -d postgres --format=custom |
  "${compose[@]}" exec -T db pg_restore -h 127.0.0.1 -U supabase_admin -d p065_recovery --exit-on-error
for pass in 1 2; do
  psql_lab -U postgres -d p065_recovery < supabase/p06-5/replay.sql > "$lab/replay-$pass"
  psql_lab -U postgres -d p065_recovery -At < supabase/p06-5/operational-manifest.sql > "$lab/operational-$pass"
  cmp "$lab/operational-original" "$lab/operational-$pass"
done
cmp "$lab/replay-1" "$lab/replay-2"
printf '%s\n' 'PASS two isolated-clone replays preserved canonical projections and private operational state'

run_upgrade_test
