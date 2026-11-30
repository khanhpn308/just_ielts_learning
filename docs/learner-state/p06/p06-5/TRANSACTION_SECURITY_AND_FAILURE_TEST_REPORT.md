# Transaction security and failure tests

## Reproduce

Run with Python 3.12 and the pinned predecessor Docker images. The runner uses ephemeral loopback listeners, genuine native GoTrue sign-ins and provisioned restricted PostgreSQL logins. Test-only operators provision fixtures, terminate a backend, inject and remove faults, and dump and restore the disposable clone.

```sh
bash supabase/tests/run-p06-5.sh
bash tutor/p06-2/run.sh --mcp
bash supabase/tests/run-p06-3.sh
bash supabase/tests/run-p06-4.sh
bash supabase/tests/run-p01.sh
bash supabase/tests/run-p02.sh
ruff check tutor/p06-5 supabase/tests/p06_5_submission.py
bash -n supabase/tests/run-p06-5.sh
git diff --cached --check
gitleaks git --staged --redact=100 --no-banner
```

To rerun inherited P03/P04/P05 correctness and the original P04 clone replay with the additive migrations installed, extract the pre-scale section of the original runner to a temporary script. Clean it up when the run exits.

```sh
p065_history=$(mktemp)
trap 'rm -f -- "$p065_history"' EXIT
python3.12 - "$p065_history" <<'PY'
from pathlib import Path
import sys

runner = Path("supabase/tests/run-p05.sh").read_text()
runner = runner.replace('cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."', 'pwd >/dev/null')
runner = runner.replace(
    'in supabase/migrations/*_p0[12345]_*.sql; do',
    'in supabase/migrations/*_p0[12345]_*.sql supabase/migrations/*_p06_[345]_*.sql; do',
)
Path(sys.argv[1]).write_text(runner.split('if [[ ${1:-} != --smoke ]]; then', 1)[0])
PY
bash "$p065_history"
```

## Assertions

| Area | Fixture and condition |
| --- | --- |
| Atomicity | An invalid second event cannot register. An injected second-event projector error and a deferred progress constraint error roll back the entire batch, including the P04 compatibility rows. |
| Uncertain commit | Terminate the restricted connection before its transaction commits and verify that the batch and progress are absent. Drop the response after a real commit and recover the original receipt from a separate connection. |
| Order and limits | Verify ordinal and policy splits, reject attempts to close before verified predecessors, and exercise cardinality-based and byte-based splitting on bounded synthetic inputs. |
| Consent and concurrency | Hold actual owner locks for settings and submissions. Verify a duplicate race commits once. Competing plans and stale checkpoints surface conflicts. An independent owner can progress. |
| Recovery and closure | Verify fresh process recovery, exact retries, read-back failure, prior digest corruption, expired and revoked suffixes, explicit reconciliation, repeated end, no-save with a committed prefix and late unsupported work. |
| Learning integrity | Confirm real P06.3 captures, original timestamps, two distinct same-day failures with one counted review, standing consent, and no unsupported projection or curriculum completion derived from closure. |
| Security | Confirm the restrictive historical policy still denies an exact legacy fixture intent for an enrolled owner. Reject wrong scope, digest, document and table/administrative access. Recheck native Auth sessions. Scan service logs for synthetic credentials and private canaries. |
| Recovery clone | Compare two deterministic rebuilds of 16 canonical relations and the private operational hashes against the original backup. Check P06.3 attestation and P04 proof linkage and both consent bases. |

Timing includes the loopback Auth check and launcher round trips. The test prints manifest and progress storage measurements for its disposable fixtures. Reuse the prior P05 scale evidence for unchanged read behavior. P07 owns a representative storage and recovery study. AC-11 and AC-15 remain open.

[Historical test evidence](../../p04/TRANSACTION_SECURITY_AND_REPLAY_REPORT.md) · [P05 benchmark](../../p05/SECURITY_AND_QUERY_PERFORMANCE_REPORT.md#checkpoint-benchmark) · [Supabase Auth sessions](https://supabase.com/docs/guides/auth/sessions) · [Supabase Data API changelog](https://supabase.com/changelog/45329-breaking-change-tables-not-exposed-to-data-and-graphql-api-automatically)
