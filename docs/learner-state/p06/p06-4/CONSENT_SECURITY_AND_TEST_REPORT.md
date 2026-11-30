# Consent security and test report

## Reproduce

Use CPython 3.12, the predecessor's P06.1 Python dependencies and the same digest-pinned PostgreSQL 17.6, GoTrue and PostgREST images. The runner provisions disposable synthetic learners, ephemeral loopback endpoints and independent restricted database logins. The migration starts disabled. Authentication, receipt recovery and the historical submit route use genuine signed native tokens. The private checks connect using provisioned PostgreSQL logins.

```sh
bash supabase/tests/run-p06-3.sh
bash supabase/tests/run-p06-4.sh
bash tutor/p06-2/run.sh --mcp
ruff check tutor/p06-4 supabase/tests/p06_4_consent.py
bash -n supabase/tests/run-p06-4.sh
git diff --cached --check
gitleaks git --staged --redact=100 --no-banner
```

Run the historical P03/P04/P05 HTTP tests and two P04 clone replays with both additive migrations installed. The extraction leaves P05 scale acceptance on the predecessor evidence and keeps archived runners unchanged.

```sh
python3 - <<'PY' | bash
from pathlib import Path

runner = Path("supabase/tests/run-p05.sh").read_text()
runner = runner.replace('cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."', 'pwd >/dev/null')
runner = runner.replace(
    'in supabase/migrations/*_p0[12345]_*.sql; do',
    'in supabase/migrations/*_p0[12345]_*.sql '
    'supabase/migrations/*_p06_3_evidence.sql supabase/migrations/*_p06_4_save_authorization.sql; do',
)
print(runner.split('if [[ ${1:-} != --smoke ]]; then', 1)[0])
PY
```

## Predecessor results

- The committed P06.3 baseline passed all 63 evidence checks, including native Auth revocation, exact digests and all 18 canonical relation hashes.
- P06.2 R3 passed 14 deterministic routing and seven challenge tests. Its combined live run passed 93 checks, including both P06.1 MCP response forms and the P05-backed protected route matrix.
- The P03/P04/P05 correctness and clone run passed 230 named checks with the P06.3 and P06.4 migrations installed. Both P04 clone replays produced identical 16-relation manifests. The P05 scale run was outside this scoped correctness rerun. AC-11 remains open.

## P06.4 restricted runtime result

The final isolated run passed 59 named checks. New preparation, stop and consent operations preserved all 18 canonical relation hashes. A historical fixture for a separate synthetic owner seeded an exact committed lexical introduction before enrollment, which let the run prove deduplication and the opening-before-encounter dependency after enrollment. The consent race held a real settings transaction open while both the guarded submission check and the historical RPC reached their lock timeouts. A retry after the revocation committed rejected the old grant. The run found no fixture credentials, bearer tokens or private checkpoint canary in PostgreSQL, GoTrue or PostgREST logs. Gitleaks 8.30.1 found no secrets in the final staged diff or the scoped test output. The added-line privacy scan found no addresses, learner UUIDs or private paths. The staged inventory matched the 14 artifacts listed in the implementation report.

## Boundaries exercised

| Area | Check |
| --- | --- |
| Learner intent | Genuine signed native sessions, Manual Save and bilingual session-end intent. A model assertion, missing intent, quoted or hypothetical text, exercise-only completion and denied confirmation issue no grant. |
| Scope and exactness | Ambiguous session selection, foreign owner or Auth session, wrong client or resource, modified document or confirmation digest, incorrect revision, invalid evidence, expired and revoked grants. |
| Consent ordering | Default off, separately authenticated opt-in, revoke and query, idempotent settings action, and a submission check waiting behind a consent revocation on the actual owner row. |
| Session and manifest | Homogeneous and mixed-policy plans, private opening and authoritative absence, required gaps, deterministic oversized chunks, preserved revision/time/IDs, final close placement and pending dispositions. |
| Direct RPC and history | Exact legacy synthetic intent cannot write for an enrolled learner. Exact old receipt recovery works. The canonical 18-relation hash is identical across the new preparation, settings and no-save flows. |
| Database roles | Forced RLS, NOLOGIN/NOBYPASSRLS function owner, fixed search path, no exposed private route, and no direct canonical or grant table access for scoped logins. |

The GoTrue user lookup verifies the presented bearer against the Auth server. The current official Supabase docs advise checking server-side live Auth session state for revocation-sensitive operations. Supabase separates Data API table privileges from RLS and function execution privileges. PostgreSQL Read Committed statements and row locks supply the transaction ordering used here. The controlled local installation uses catalog checks to review actual owners, privileges and policies. The Supabase CLI advisor workflow targets a CLI-managed local stack. P06.4 runs against the existing separate Compose lab. [Supabase Auth user verification](https://supabase.com/docs/reference/javascript/auth-getuser) · [Supabase sessions](https://supabase.com/docs/guides/auth/sessions) · [Supabase API security](https://supabase.com/docs/guides/api/securing-your-api) · [Supabase Data API changelog](https://supabase.com/changelog/45329-breaking-change-tables-not-exposed-to-data-and-graphql-api-automatically) · [PostgreSQL isolation](https://www.postgresql.org/docs/current/transaction-iso.html) · [PostgreSQL row locks](https://www.postgresql.org/docs/current/explicit-locking.html) · [PostgreSQL function security](https://www.postgresql.org/docs/current/sql-createfunction.html#SQL-CREATEFUNCTION-SECURITY)
