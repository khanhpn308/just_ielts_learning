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
| Recovery and closure | Verify fresh process recovery, exact retries, read-back failure, prior digest corruption, expired and revoked suffixes, explicit reconciliation, repeated end, no-save with a committed prefix, failed durable metadata capture before commit, uncertain observe commit with exact timestamp retry, and late unsupported work across restart. |
| Learning integrity | Confirm real P06.3 captures, original timestamps, two distinct same-day failures with one counted review, standing consent, and no unsupported projection or curriculum completion derived from closure. |
| Security | Confirm the restrictive historical policy still denies an exact legacy fixture intent for an enrolled owner. Reject wrong scope, digest, document and table/administrative access. Recheck native Auth sessions. Scan service logs for synthetic credentials and private canaries. |
| Recovery clone | Compare two deterministic rebuilds of 16 canonical relations and the private operational hashes against the original backup. Check P06.3 attestation and P04 proof linkage and both consent bases. |

## Results

### Predecessor and integrated history validation

All predecessor suites and integrated history checks passed against the unchanged P01–P06.4 components and additive P06.5 migrations (`tutor/p06-5/submission.py` and `supabase/tests/p06_5_submission.py` are not exercised by predecessor runners):

- `run-p01.sh`: 16 event types, 28 negative schema cases, receipt, and committed envelope passed.
- `run-p02.sh`: 90 checks passed.
- `tutor/p06-2/run.sh --mcp`: 14 deterministic routing tests, 7 challenge tests, and 93 live MCP/protected-route checks passed.
- `run-p06-3.sh`: 63 evidence checks passed.
- `run-p06-4.sh`: 59 consent and manifest-planning checks passed.
- `run-p05.sh --smoke`: 56 retrieval smoke checks passed.
- Integrated P03/P04/P05 correctness and clone replay (`*_p0[12345]_*.sql` plus `*_p06_[345]_*.sql`): 230 checks passed and two P04 mixed-history clone replays produced identical 16-relation manifests (`AC-11` scale remains separate).

### P06.5 restricted runtime result

Independent testing of checkpoint `76f8e06bcaad77116e866b771f86a996ff5042e6` confirmed that when `observe` failed before commit after a `session_end` manifest was authorized, `DurableIngress.learner_action` returned `OBSERVED` with `durable_capture: PENDING`, held the metadata only in `_capture_pending`, left zero rows in `ielts_p065_private.observed`, and allowed a restarted gateway to close the session as `CLOSED_VERIFIED`.

After remediating `tutor/p06-5/submission.py` to fail closed (`CAPTURE_NOT_DURABLE`) with pre-action state rollback and exact-retry clock preservation, `bash supabase/tests/run-p06-5.sh` passed all 65 runtime checks and two isolated-clone replays with identical canonical and operational hashes. Measured timings and storage bytes in that disposable run:

- `close plus two verified reads`: `1146.6 ms`
- `102-event prefix with transaction verification`: `2159.1 ms`
- `private manifest and progress bytes`: `85557|6269 10277`

Timing includes the loopback Auth check and launcher round trips. The test prints manifest and progress storage measurements for its disposable fixtures. Reuse the prior P05 scale evidence for unchanged read behavior. P07 owns a representative storage and recovery study. AC-11 and AC-15 remain open.

[Historical test evidence](../../p04/TRANSACTION_SECURITY_AND_REPLAY_REPORT.md) · [P05 benchmark](../../p05/SECURITY_AND_QUERY_PERFORMANCE_REPORT.md#checkpoint-benchmark) · [Supabase Auth sessions](https://supabase.com/docs/guides/auth/sessions) · [Supabase Data API changelog](https://supabase.com/changelog/45329-breaking-change-tables-not-exposed-to-data-and-graphql-api-automatically)
