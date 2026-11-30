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

| Area | Gate(s) | Fixture and condition |
| --- | --- | --- |
| Atomicity | A | An invalid second event cannot register. An injected second-event projector error and a deferred progress constraint error roll back the entire batch, including the P04 compatibility rows. |
| Uncertain commit | B | Terminate the restricted connection before its transaction commits and verify that the batch and progress are absent. Drop the response after a real commit and recover the original receipt from a separate connection. |
| Order and limits | B | Verify ordinal and policy splits, reject attempts to close before verified predecessors, and exercise cardinality-based and byte-based splitting on bounded synthetic inputs. |
| Consent and concurrency | C | Hold actual owner locks for settings and submissions. Verify a duplicate race commits once. Competing plans and stale checkpoints surface conflicts. An independent owner can progress. |
| Recovery and closure | D, E, F | Verify fresh process recovery, exact retries, read-back failure, prior digest corruption, expired and revoked suffixes, explicit reconciliation, repeated end, no-save with a committed prefix, fail-closed `activity` coordination, failed pre-commit `observe` after an authorized `session_end` manifest with immediate restart and zero `observed` rows (`ACTIVITY_RECONCILIATION_REQUIRED` until explicit `reconcile`), uncertain `observe` commit with exact timestamp retry, authoritative `DENIED` `observe` rejection without retry caching, closed-session activity rejection, and late unsupported work across restart. |
| Learning integrity | F | Confirm real P06.3 captures, original timestamps, two distinct same-day failures with one counted review, standing consent, and no unsupported projection or curriculum completion derived from closure. |
| Security | C, G | Confirm the restrictive historical policy still denies an exact legacy fixture intent for an enrolled owner. Reject wrong scope, digest, document and table/administrative access. Recheck native Auth sessions. Scan service logs for synthetic credentials and private canaries. |
| Recovery clone | G | Compare two deterministic rebuilds of 16 canonical relations and the private operational hashes (including `activity_fences` invariant checks) against the original backup. Check P06.3 attestation and P04 proof linkage and both consent bases. |

## Historical results (pre-R3; not current acceptance)

The following evidence is retained for historical traceability. Its prior R1/R2 labels and fence semantics are superseded by the exact-SHA sequence in the R3 report.

### Predecessor and integrated history validation

All predecessor suites and integrated history checks passed against the unchanged P01–P06.4 components and additive P06.5 migrations at checkpoint `76f8e06`/`5fb231c` (`tutor/p06-5/submission.py` and `supabase/tests/p06_5_submission.py` are not exercised by predecessor runners; R2 changes are confined to P06.5 files and only P06.5 tests and clone replays were rerun after R2 remediation):

- `run-p01.sh`: 16 event types, 28 negative schema cases, receipt, and committed envelope passed.
- `run-p02.sh`: 90 checks passed.
- `tutor/p06-2/run.sh --mcp`: 14 deterministic routing tests, 7 challenge tests, and 93 live MCP/protected-route checks passed.
- `run-p06-3.sh`: 63 evidence checks passed.
- `run-p06-4.sh`: 59 consent and manifest-planning checks passed.
- `run-p05.sh --smoke`: 56 retrieval smoke checks passed.
- Integrated P03/P04/P05 correctness and clone replay (`*_p0[12345]_*.sql` plus `*_p06_[345]_*.sql`): 230 checks passed and two P04 mixed-history clone replays produced identical 16-relation manifests (`AC-11` scale remains separate).

### P06.5 restricted runtime result

- **R1 checkpoint `76f8e06bcaad77116e866b771f86a996ff5042e6`**: Independent testing confirmed that when `observe` failed before commit after a `session_end` manifest was authorized, `DurableIngress.learner_action` returned `OBSERVED` with `durable_capture: PENDING`, held the metadata only in `_capture_pending`, left zero rows in `ielts_p065_private.observed`, and allowed a restarted gateway to close the session as `CLOSED_VERIFIED`.
- **R2 checkpoint `5fb231cbc53cdd78269aaef75c7d391140d1ae2a`**: Independent reproduction of the exact R2 sequence (authorize `session_end` manifest -> `begin_reading` -> `submit` with `observe` pre-commit `OSError` -> `CAPTURE_NOT_DURABLE` and `0` `observed` rows -> immediate gateway restart without retry -> `resume`) confirmed the session could still execute the prior manifest and report `CLOSED_VERIFIED`.
- **R2 remediation verification**: Added the durable `ielts_p065_private.activity_fences` boundary under `request_v1` operation `activity` (plus pre-presentation/pre-acceptance coordination and authoritative rejection handling in `DurableIngress`, and fence checks in `snapshot`, `register`, `execute`/`read`, `reconcile`, `stop`, and `replay.sql`). Afterward, `bash supabase/tests/run-p06-5.sh` passed all 73 runtime checks and two isolated-clone replays with identical canonical and operational hashes (`ruff check` also passed with `All checks passed!`). Measured timings and storage bytes in that disposable run:

- `close plus two verified reads`: `1127.4 ms`
- `102-event prefix with transaction verification`: `2113.5 ms`
- `private manifest and progress bytes`: `88147|7576 10977`

Timing includes the loopback Auth check and launcher round trips. The test prints manifest and progress storage measurements for its disposable fixtures. Reuse the prior P05 scale evidence for unchanged read behavior. P07 owns a representative storage and recovery study. AC-11 and AC-15 remain open.

[Historical test evidence](../../p04/TRANSACTION_SECURITY_AND_REPLAY_REPORT.md) · [P05 benchmark](../../p05/SECURITY_AND_QUERY_PERFORMANCE_REPORT.md#checkpoint-benchmark) · [Supabase Auth sessions](https://supabase.com/docs/guides/auth/sessions) · [Supabase Data API changelog](https://supabase.com/changelog/45329-breaking-change-tables-not-exposed-to-data-and-graphql-api-automatically)

## R3 evidence update

| Evidence | Exact tested SHA | Result |
| --- | --- | --- |
| [Integrated history #1](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46388995265) | ac508ccb606292f9d670863d68c25ddd0131a23e | 228 markers, exit 0; subsequent unrelated P06.2 setup failed |
| [Remaining regression #2](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46390379609) | ee6b41a503a63f0997446453f42a0f0ea3a026bc | 21 deterministic tests; 93 MCP, 63 evidence, 59 consent markers; all exits 0 |
| [Paired controls #4](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46392671158) | 3c576cc3484b8a013182cfa8d2f68c048d1e84e0 | R2 9 markers; R3 7 markers; both exits 0 |
| [Mutation #5](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46395585963) | ef2065440127bb6d07beb15c574886f1a68d0d6a | Baseline 9, M1 5, M2 6, M3 6 markers; all exits 0; M3 masked |
| [Targeted M3 fault #6](https://github.com/khanhpn308/just_ielts_learning/actions/runs/46398493514) | 7e00e8b393ed1f471a64f2358991ad2ea171e9be | Baseline 7 / 84 s, mutant 7 / 67 s, both exits 0; M3 detected under privileged synthetic fault; artifact 15368312852 |

The owner reported a successful full local R3 runner including challenge 11A–G, two clone replays and R2-to-R3 upgrade after cluster isolation correction. This report does not convert the owner report to independent hosted evidence. The upgrade fixture covers unresolved fences, grants, observations and stops but does not establish historical bare-UUID reconciliation provenance. Final lint, secret/privacy and historical integrity verification remain pending. Do not accept P06.5 based on a profile exit alone.

[R3 implementation, evidence, open findings and original A–G traceability](R3_SESSION_ACTIVITY_AND_RECONCILIATION_REPORT.md).
