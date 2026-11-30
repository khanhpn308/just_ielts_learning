# Evidence security and test report

## Reproduce

Use CPython 3.12 with Unicode 15.0.0 and the existing P06.1 dependency pins. The local runners use the predecessor's digest-pinned PostgreSQL 17.6, GoTrue 2.199.0 and PostgREST 14.18 images. The P06.3 runner provisions disposable synthetic owners and distinct restricted ingress credentials. It runs the private migration with no grants to the learner, checks the disabled default, provisions the lab-only Auth grant and runs the tests. PostgreSQL stays on the Docker network. Auth and REST bind to ephemeral loopback ports.

```sh
bash supabase/tests/run-p06-3.sh
bash tutor/p06-2/run.sh
bash tutor/p06-2/run.sh --mcp
bash supabase/tests/run-p05.sh --smoke
ruff check tutor/p06-3 supabase/tests/p06_3_evidence.py
bash -n supabase/tests/run-p06-3.sh
git diff --cached --check
gitleaks git --staged --redact=100 --no-banner
```

To rerun predecessor correctness with the additive migration installed, use the setup and HTTP checks from the existing P05 runner. The extraction stops before replay and scale. Run this from the repository root.

```sh
python3 - <<'PY' | bash
from pathlib import Path
runner = Path("supabase/tests/run-p05.sh").read_text()
runner = runner.split("\n  psql_lab -U supabase_admin -c 'create database p04_recovery", 1)[0]
runner = runner.removesuffix('\nif [[ -z ${1:-} ]]; then')
runner = runner.replace('cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."', 'pwd >/dev/null')
runner = runner.replace(
    'in supabase/migrations/*_p0[12345]_*.sql; do',
    'in supabase/migrations/*_p0[12345]_*.sql supabase/migrations/*_p06_3_evidence.sql; do',
)
print(runner)
PY
```

## What the isolated checks cover

| Boundary | Coverage |
| --- | --- |
| Auth and ingress | Native signed GoTrue response capture, exact owner/installation/study/Auth session, stable source and exercise, forged IDs, missing response, expired and revoked Auth. |
| Pedagogical visibility | R3 active state and proposal controls, matched R2 feedback, withheld bundled Reading answer key, deferred save with zero Reader calls, intentional leave, and clear preview free of raw checkpoint, page, and target canaries. The P06.3 transport canary uses a schema-valid P05 response. The unmodified R3 live challenge separately exercises both real MCP wire representations. |
| Semantics and identity | Authored POS and sense, normalization, kind, pinned sources, actual teaching acknowledgement and later encounter, exact objective recalled/assisted/failed outcomes, unsupported productive and independence claims, immediate echo, qualitative Reading, non-resolving error and curriculum evidence. |
| Identity and concurrency | Frozen observation time, stable request retry, changed content and event rebinding, simultaneous exact retries, exact introduction link, and distinct same-day failures. |
| Database and privacy | Real restricted logins, Auth session checks, forced RLS, fixed function search paths, function and table ownership/grants, cross-owner denial, no direct Data API, digest verification, and scans for fixture credentials and private canaries. |
| Evidence versus authorization | Historical submit RPC rejects a correct evidence-backed event without exact save intent. No authority writes to the 18 canonical learning relations. |

The original R3 baseline run and the post-change R3 live run each passed 93 checks, including the 396 protected live registry cases and 22 indirect routes. The deterministic R3 runner passed 14 conformance tests and seven challenge tests. The baseline P05 smoke run passed 56 checks. The serial P03–P05 correctness run passed 229 checks with the additive migration installed. The full predecessor replay and scale runs remain the audited evidence at R3. [R3 report](../p06-2/ROUTING_AND_INTEGRATION_TEST_REPORT.md#independent-challenge-and-predecessor-results)

The final P06.3 run passed 63 named checks. It retained six private attestations and matched all 18 canonical relation hashes before and after the evidence run. The ordinary learner's submission received `SAVE_INTENT_REQUIRED` despite the exact evidence reference. No raw submission appeared in the retained evidence or service logs.

Gitleaks 8.30.1 found zero leaks in the final staged diff and scoped runtime logs. The staged inventory matched all 13 listed artifacts. The added-line scan found no email addresses, static learner UUIDs, credential material or private workspace paths.

An initial concurrent predecessor run missed the timing window in the existing P03 writer-lock test. The standalone rerun used the same 750 ms predecessor budget. Early P06.3 test runs also caught an overly broad echo check and P01's restriction of `ATTEMPT_RECORDED` to the four IELTS skills. The implementation now tests whole-word target exposure and uses an authenticated partial Reading exercise for the attempt test.

Current security review covered PostgreSQL row policies and safe definer functions, release notes for the pinned and current PostgreSQL 17 minor versions, and Supabase session revocation and Data API defaults. The pinned CLI's advisor help scopes its local mode to CLI-managed stacks. This lab uses a separate Compose installation. Catalog assertions against the actual lab verify the scoped grants and RLS without connecting to a hosted or unrelated database. [PostgreSQL RLS](https://www.postgresql.org/docs/current/ddl-rowsecurity.html) · [Definer functions](https://www.postgresql.org/docs/current/sql-createfunction.html#SQL-CREATEFUNCTION-SECURITY) · [PostgreSQL 17.6 notes](https://www.postgresql.org/docs/release/17.6/) · [PostgreSQL 17.12 notes](https://www.postgresql.org/docs/release/17.12/) · [Supabase sessions](https://supabase.com/docs/guides/auth/sessions) · [Supabase changelog](https://supabase.com/changelog.md)
