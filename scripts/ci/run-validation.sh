#!/usr/bin/env bash
# Run the same explicit test profiles locally or on a disposable CI runner.
set -euo pipefail
umask 077
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
profile=${1:-}
case "$profile" in
  quick|p065|regression|history|r3-remaining|r3-resume|r3-controls|r3-mutations|r3-m3-fault|r3-upgrade-provenance|r3-u1-fix|r3-u1-scaffold|r3-u1-release|r3-final-integrity|p066-preflight|p066-bridge|p066-codex-read|p066-codex-retrieval|p066-native-review|p066-codex-readback|p066-gemini-readback|r04-native-auth|r04-ui-pilot|scale) ;;
  *) echo 'Usage: run-validation.sh {quick|p065|regression|history|r3-remaining|r3-resume|r3-controls|r3-mutations|r3-m3-fault|r3-upgrade-provenance|r3-u1-fix|r3-u1-scaffold|r3-u1-release|r3-final-integrity|p066-preflight|p066-bridge|p066-codex-read|p066-codex-retrieval|p066-native-review|p066-codex-readback|p066-gemini-readback|r04-native-auth|r04-ui-pilot|scale} [new-report-directory]' >&2; exit 2 ;;
esac
if [[ -n "${2:-}" ]]; then
  mkdir -m 700 -- "$2"
  report=$(cd -- "$2" && pwd)
else
  report=$(mktemp -d)
fi
raw=$(mktemp -d)
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
  trap 'rm -rf -- "$raw"' EXIT
else
  echo "Local raw logs: $raw"
fi
summary="$report/summary.tsv"
sha=$(git rev-parse HEAD)
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
  [[ "$sha" == "$GITHUB_SHA" ]]
  [[ -z "$(git status --porcelain)" ]]
fi
tracked=clean
git diff --quiet HEAD -- || tracked=modified
{
  printf 'commit\t%s\nprofile\t%s\ntracked_tree\t%s\n' "$sha" "$profile" "$tracked"
  printf 'python\t%s\n' "$(python3.12 --version)"
  printf 'suite\texit\tpass_markers\tunittest_count\tseconds\n'
} > "$summary"
echo "Summary: $summary"

run_test() {
  local name=$1
  shift
  local log="$raw/$name.log" rc=0 started=$SECONDS markers units
  "$@" > "$log" 2>&1 || rc=$?
  markers=$(awk '/^PASS( |$)/ {n++} END {print n+0}' "$log")
  units=$(awk '/^Ran [0-9]+ tests? in / {n+=$2} END {print n+0}' "$log")
  printf '%s\t%s\t%s\t%s\t%s\n' "$name" "$rc" "$markers" "$units" "$((SECONDS-started))" | tee -a "$summary"
  if (( rc != 0 )); then
    # Fixed labels only: never emit exception messages, assertion values or raw logs.
    python3.12 - "$log" <<'PY' | tee -a "$summary"
import re
import sys
from pathlib import Path
from collections import Counter

allowed = {"AssertionError", "RuntimeError", "ModuleNotFoundError", "ImportError",
           "FileNotFoundError", "PermissionError", "TimeoutError", "OSError",
           "KeyError", "ValueError", "TypeError", "AttributeError", "ReadFailure",
           "ValidationError", "HTTPError", "CalledProcessError"}
counts = Counter()
phases = {"checkout_start", "checkout_done", "mount_permissions_ok", "lab_start", "lab_done"}
phases.update({"readback_p05_auth_grants", "readback_p05_enable", "readback_p061_auth",
               "readback_retrieval_start", "readback_python_start", "readback_context",
               "readback_capture", "readback_decline", "readback_mcp_start", "readback_before",
               "readback_approve", "readback_registered", "readback_execute", "readback_after",
               "readback_retry", "readback_foreign", "gemini_cli_list", "gemini_core_read",
               "lifecycle_patch", "lifecycle_resolver", "lifecycle_direct_deny",
               "lifecycle_first_save", "lifecycle_transitions", "lifecycle_mixed_replay", "session_boundary_patch", "trusted_approval_candidate", "trusted_consent_e2e",
               "consent_first_save", "consent_forged_check", "consent_operator_review",
               "consent_direct_and_tamper", "consent_registration_fault", "consent_registration_retry", "mvp_save_recovery"})
last_phase = None
readback_lines = []
with Path(sys.argv[1]).open(errors="replace") as stream:
    for line in stream:
        if line.startswith("CONTROL_PHASE ") and line.strip().split(" ", 1)[1] in phases:
            last_phase = line.strip().split(" ", 1)[1]
        location = re.fullmatch(r"READBACK_TEST_LINE (_ci_p066_readback\.py|p066_codex_readback_client\.py):([0-9]{1,4})", line.strip())
        if location:
            readback_lines.append(location[0].split(" ", 1)[1])
        consent_location = re.fullmatch(r"CONSENT_TEST_LINE (_ci_p066_native\.py:[0-9]{1,4})", line.strip())
        if consent_location:
            readback_lines.append(consent_location[1])
        lifecycle = re.fullmatch(r"LIFECYCLE_DIAGNOSTIC (R04_LIFECYCLE_FUNCTION_MISSING|R04_LIFECYCLE_ANCHOR_MISMATCH|R04_LIFECYCLE_METADATA_CHANGED|LIFECYCLE_DDL_OWNERSHIP|LIFECYCLE_DDL_FAILED)", line.strip())
        if lifecycle:
            counts[lifecycle[1]] += 1
        mvp = re.fullmatch(r"MVP_RECOVERY_CHECK (revision|receipt|save_state|item|checkpoint|next_action|read_only)", line.strip())
        if mvp:
            counts["MVP_RECOVERY_" + mvp[1]] += 1
        lowered = line.lower()
        if "permission denied" in lowered:
            counts["permission_denied"] += 1
        if "no space left on device" in lowered:
            counts["disk_space"] += 1
        if "dependency failed to start" in lowered or "container is unhealthy" in lowered:
            counts["container_unhealthy"] += 1
        if "not a valid object name" in lowered or "invalid reference" in lowered:
            counts["git_ref_unavailable"] += 1
        match = re.match(r"^([A-Za-z_][A-Za-z0-9_.]{0,120}):", line)
        if match:
            kind = match[1].rsplit(".", 1)[-1]
            if kind in allowed:
                counts[kind] += 1
        # Only source filenames and numeric lines for the deterministic synthetic router tests.
        if Path(sys.argv[1]).name == "p062-deterministic.log":
            router_location = re.match(r'^\s*File "[^"]*/tutor/p06-2/(conformance\.py|routing\.py|corpus\.py|challenge\.py|retrieval\.py)", line ([0-9]{1,4}),', line)
            if router_location:
                readback_lines.append(router_location[1] + ":" + router_location[2])
        if Path(sys.argv[1]).name == "p065-runtime-replay.log":
            location = re.match(r'^\s*File "[^"]*/supabase/tests/(p06_5_submission\.py|p06_5_challenge\.py|p03_http\.py|p05_http\.py|p06_4_consent\.py)", line ([0-9]{1,4}),', line)
            if location:
                readback_lines.append(location[1] + ":" + location[2])
        if line.startswith("FAIL: "):
            counts["unittest_failure"] += 1
        elif line.startswith("ERROR: "):
            counts["error_line"] += 1
if last_phase is not None:
    print(f"control_phase\t{last_phase}")
for location in readback_lines[-4:]:
    print(f"test_location\t{location}")
for label, count in sorted(counts.items()):
    print(f"diagnostic\t{label}\t{count}")
if not counts:
    print("diagnostic\tUNCLASSIFIED\t1")
PY
  fi
  return "$rc"
}
case "$profile" in
  quick)
    run_test p062-deterministic bash tutor/p06-2/run.sh
    ;;
  p065)
    run_test p065-runtime-replay bash supabase/tests/run-p06-5.sh
    ;;
  regression)
    run_test p062-live-mcp bash tutor/p06-2/run.sh --mcp
    run_test p063 bash supabase/tests/run-p06-3.sh
    run_test p064 bash supabase/tests/run-p06-4.sh
    ;;
  history)
    run_test integrated-history bash scripts/ci/run-integrated-history.sh
    ;;
  r3-remaining|r3-resume)
    if [[ "$profile" == r3-remaining ]]; then
      run_test integrated-history bash scripts/ci/run-integrated-history.sh
    fi
    run_test p062-deterministic bash tutor/p06-2/run.sh
    run_test p062-mcp-with-r3 bash scripts/ci/run-integrated-regression.sh p062
    run_test p063-with-r3 bash scripts/ci/run-integrated-regression.sh p063
    run_test p064-with-r3 bash scripts/ci/run-integrated-regression.sh p064
    ;;
  r3-controls)
    run_test r2-negative-control bash scripts/ci/run-r3-controls.sh baseline
    run_test r3-positive-control bash scripts/ci/run-r3-controls.sh fixed
    ;;
  r3-mutations)
    run_test r3-mutation-baseline bash scripts/ci/run-r3-mutations.sh baseline
    run_test r3-m1-registration-detected bash scripts/ci/run-r3-mutations.sh m1
    run_test r3-m2-confirmation-detected bash scripts/ci/run-r3-mutations.sh m2
    run_test r3-m3-masked-control bash scripts/ci/run-r3-mutations.sh m3
    printf 'mutation_m3\tMASKED_IN_TESTED_SCENARIO_NOT_DETECTED\n' | tee -a "$summary"
    ;;
  r3-m3-fault)
    run_test r3-m3-fault-baseline bash scripts/ci/run-r3-mutations.sh baseline closure-fault
    run_test r3-m3-fault-detected bash scripts/ci/run-r3-mutations.sh m3 closure-fault
    printf 'mutation_m3_fault\tDETECTED_UNDER_PRIVILEGED_SYNTHETIC_FAULT\n' | tee -a "$summary"
    ;;
  r3-upgrade-provenance)
    run_test r3-u1-reproduction bash scripts/ci/run-r3-controls.sh upgrade-provenance
    printf 'finding_u1\tREPRODUCED_NOT_ACCEPTANCE_PASS\n' | tee -a "$summary"
    ;;
  r3-u1-fix)
    run_test r3-u1-open-history bash scripts/ci/run-r3-controls.sh upgrade-fix-open
    run_test r3-u1-closed-history bash scripts/ci/run-r3-controls.sh upgrade-fix-closed
    printf 'finding_u1_fix\tCANDIDATE_VERIFIED\n' | tee -a "$summary"
    ;;
  r3-u1-scaffold)
    run_test r3-u1-cli-scaffold bash scripts/ci/generate-u1-migration.sh
    awk -F '\t' '$1 == "migration_file" && $2 ~ /^[0-9]+_p06_5_u1_legacy_provenance\.sql$/ && length($2) == length("20261130060000_p06_5_u1_legacy_provenance.sql") { print; n++ } END { if (n != 1) exit 2 }' "$raw/r3-u1-cli-scaffold.log" | tee -a "$summary"
    ;;
  r3-u1-release)
    run_test r3-u1-release-open bash scripts/ci/run-r3-controls.sh upgrade-fix-open
    run_test r3-u1-release-closed bash scripts/ci/run-r3-controls.sh upgrade-fix-closed
    run_test r3-runtime-replay-upgrade bash supabase/tests/run-p06-5.sh
    ;;
  r3-final-integrity)
    run_test r3-final-integrity bash scripts/ci/run-final-integrity.sh
    ;;
  p066-preflight)
    run_test p066-capability-preflight bash scripts/ci/run-p066-preflight.sh
    ;;
  p066-bridge)
    run_test p066-bridge-unit python3.12 tutor/p06-6/test_bridge.py
    run_test p066-bridge-runtime bash scripts/ci/run-p066-bridge.sh
    ;;
  p066-codex-read)
    run_test p066-codex-read bash scripts/ci/run-p066-codex-read.sh
    ;;
  p066-codex-retrieval)
    run_test p066-codex-retrieval bash scripts/ci/run-p066-codex-retrieval.sh
    ;;
  p066-native-review)
    run_test r04-native-capture-unit python3.12 tutor/p06-6/test_native_capture.py
    PYTHONPATH=tutor/p06-6:tutor/p06-5:tutor/p06-4:tutor/p06-3:tutor/p06-2:supabase/p04:supabase/p06-1:supabase/p02 \
      run_test r04-native-recall-unit python3.12 tutor/p06-6/test_native_recall.py
    run_test p066-native-review-bridge-unit python3.12 tutor/p06-6/test_bridge.py
    PYTHONPATH=tutor/p06-6:tutor/p06-5:tutor/p06-4:tutor/p06-3:tutor/p06-2:supabase/p04:supabase/p06-1:supabase/p02 \
    run_test p066-native-review-unit python3.12 tutor/p06-6/test_native_console.py
    run_test p066-native-review-runtime bash scripts/ci/run-p066-native-review.sh
    ;;
  p066-codex-readback)
    run_test p066-codex-readback bash scripts/ci/run-p066-codex-readback.sh
    ;;
  p066-gemini-readback)
    run_test p066-gemini-readback bash scripts/ci/run-p066-gemini-readback.sh
    ;;
  r04-ui-pilot)
    run_test r04-ui-issuer-syntax node --check pilot/chatgpt-issuer/issuer.mjs
    run_test r04-ui-pilot-unit node pilot/chatgpt-issuer/test_ui_pilot.mjs
    ;;
  r04-native-auth)
    run_test session-recovery-unit python3.12 tutor/p06-6/test_session_recovery.py
    PYTHONPATH=tutor/p06-6:tutor/p06-3:tutor/p06-2:supabase/p04:supabase/p06-1 run_test session-recovery-recall-regression python3.12 tutor/p06-6/test_native_recall.py
    run_test r04-native-auth-unit python3.12 pilot/chatgpt-issuer/test_native_auth.py
    run_test r04-native-transport-unit python3.12 pilot/chatgpt-issuer/test_native_transport.py
    python3.12 -m pip install --disable-pip-version-check -r pilot/chatgpt-issuer/native-requirements.txt
    PYTHONPATH=tutor/p06-6:tutor/p06-5:tutor/p06-4:tutor/p06-3:tutor/p06-2:supabase/p04:supabase/p06-1:supabase/p02 \
      run_test r04-native-bootstrap-unit python3.12 pilot/chatgpt-issuer/test_native_bootstrap.py
    run_test r04-native-readback-unit python3.12 pilot/chatgpt-issuer/test_native_readback.py
    run_test r04-native-readback-probe-unit python3.12 pilot/chatgpt-issuer/test_native_readback_probe.py
    run_test r04-native-enrollment-probe-unit python3.12 pilot/chatgpt-issuer/test_native_enrollment_probe.py
    ;;
  scale)
    run_test p05-scale bash supabase/tests/run-p05.sh --scale
    ;;
esac
printf 'profile_result\tPASS\n' | tee -a "$summary"
