# Infrastructure setup

Run from the repository root with Docker Engine, Compose v2 or later, Bash, and Python 3.12. The local test runner creates a fresh `ielts-p02` Compose project, generates ignored synthetic credentials, provisions two identities through GoTrue's admin API, applies the P01 and P02 migrations, and runs SQL and HTTP checks. Add `--codex` to test with Codex CLI 0.172.0 as well.

```bash
bash supabase/tests/run-p02.sh
bash supabase/tests/run-p02.sh --codex
```

The runner requires exclusive use of its project name and host ports 55421 and 55422. Its exit trap removes the stack. After an interrupted run, `bash supabase/tests/run-p02.sh --down` removes this specific project. The PostgreSQL data directory is temporary. Sanitized case outcomes go to stdout. Local logs and configuration live under ignored `supabase/p02/.local/`.

| Component | Configuration |
| --- | --- |
| Supabase PostgreSQL | PostgreSQL 17.6 from the official Supabase 17-series image, pinned by digest in [Compose](../../../supabase/p02/compose.yaml). Database port has zero host bindings. |
| GoTrue | v2.199.0 and genuine `auth.users` plus sessions. HTTP published only on `127.0.0.1:55421`. Email/password login enabled, public and anonymous sign-up disabled. |
| PostgREST | v14.18, one pooled database connection, only `ielts_p02_api` in exposed schemas, one-row cap, zero host bindings. Compose tests probe it inside the bridge. |
| MCP gateway | Python 3.12.12 image, read-only filesystem, unprivileged user, no signer, admin key or database password in its configuration. HTTP published only on `127.0.0.1:55422`. |
| Migration history | The runner applies each checked-in file with `psql --single-transaction` and records the filename-derived version, name and SHA-256 in a lab-only `supabase_migrations.schema_migrations` table. This is the Compose runner's history, independent of Supabase CLI migration tracking. |

The tracked CLI config is the P01 baseline. Its Data API remains off. Compose supplies a separate, internal-only API configuration so genuine PostgREST can be tested with authenticated requests. Loopback is the local lab boundary. A privileged host or Docker operator can inspect containers and can access the internal network.

Genuine Supabase `postgres` needs explicit `SET` membership to transfer RPC ownership. The P02 migration uses it inside the migration transaction, then disables `SET` again. The lab also verifies the P01 Auth grants under the actual platform owner. Granting directly to a named migration role worked. An earlier attempt using a `CURRENT_USER` role specifier lost the backend connection on this image, so the migration uses the verified `postgres` role name. Historical P01 files remain intact. See the [privilege matrix](ROLE_AND_PRIVILEGE_MATRIX.md) for Auth-owned grants and effective privileges. [Supabase Docker configuration](https://supabase.com/docs/guides/self-hosting/docker) · [Supabase CLI v3 changelog](https://supabase.com/changelog/supabase-cli-v3)
