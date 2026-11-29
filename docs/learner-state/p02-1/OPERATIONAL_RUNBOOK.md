# Operational runbook

Use a WSL terminal at the repository root. The local pilot needs WSL, local Docker, Bash, Python 3, `flock`, `ss`, and the digest-pinned images already on the host. The isolated script refuses to pull images. The ports `127.0.0.1:55421` and `127.0.0.1:55422` must be free. The P02 regression stack uses the same ports and must be down before starting this separate Compose project. Do the same teardown before running the P02 regression suite.

```bash
bash supabase/p02-1/pilot.sh start
bash supabase/p02-1/pilot.sh status
bash supabase/p02-1/pilot.sh diagnose
bash supabase/p02-1/pilot.sh logs
```

`start` provisions two synthetic identities, applies the existing three migrations and Auth grants to a fresh tmpfs database, loads P02 fixtures, and starts the gateway. The status probe verifies GoTrue health and the unauthenticated MCP challenge. Run `diagnose` for authenticated MCP and internal RPC access. It drives the loopback GoTrue consent API directly and performs a local OAuth exchange, revocation and log-canary scan. The logs command reports filtered counts. Keep detailed container logs private because failure output can contain sensitive request data. Do not open the local Auth diagnostic listener to public traffic, including its diagnostic DCR endpoint.

The pilot uses Compose project `ielts-p02-1` and creates ephemeral synthetic credentials in `/dev/shm/ielts-p021-<uid>/lab.env`. The directory is mode 0700 and the file is mode 0600. No persistent secret file is required. Docker and local machine administrators can inspect the container environment. Database and PostgREST are bridge-only. No actual learner history is imported. The prior P02 regression cleanup is unchanged.

## Restart and shutdown

```bash
bash supabase/p02-1/pilot.sh restart-gateway
bash supabase/p02-1/pilot.sh diagnose
bash supabase/p02-1/pilot.sh test-upstream-outage
bash supabase/p02-1/pilot.sh down
bash supabase/p02-1/pilot.sh status
```

The outage test stops only the pilot's internal PostgREST and restores it at exit. Run the full diagnostic after recovery to verify reads. Stop the tunnel first if a later trial is running. Run `down` to remove only the pilot Compose resources and its volatile credentials. This discards synthetic fixtures and sessions. The next start generates new credentials. On interrupted startup, run status and down before a fresh start. After WSL shutdown, down can remove stale containers using the fixed project label even when the tmpfs credentials are gone. Start a fresh pilot, then reauthorize synthetic users for the reviewed OAuth service if it has also lost state.

## Tunnel and OAuth once approved

A reachable HTTPS issuer, authorized ChatGPT plugin, valid runtime key, successful poll, and ready tunnel are additional links required for the remote path. After gateway interruption, restore services and repeat health and an authorized read. After tunnel interruption, check local upstream first, restart through the selected supported lifecycle command, then check process, liveness, readiness, polling and an actual forwarded read. Use the full [tunnel procedure](TUNNEL_SETUP.md).

Before the seven-day runtime key expires, verify the same tunnel association and create a replacement with the same minimum permissions. Stop the old runtime, inject the new key in the owner terminal, start a single process, confirm polling/readiness and revoke the old key. For an expired key, capture the sanitized status and use the same procedure. Rotate OAuth client credentials via the approved issuer and plugin UI. Revoke the old OAuth grant or unlink the plugin, then connect and consent again. If the issuer signing key rotates, verify key IDs and discovery plus old-token behavior under the approved overlap/revocation policy. Obtain explicit authorization before changing any external service.

A local pilot is available only while the host is awake, WSL and Docker are up, the gateway and runtime are running, and the issuer and credentials are valid. There is no autostart, persistent service, external deployment or production failover.
