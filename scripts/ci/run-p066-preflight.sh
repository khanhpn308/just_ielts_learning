#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
export PYTHONDONTWRITEBYTECODE=1
base=fe81ec41dd90b9dce14352c42d3d8bb001bb44d1
git merge-base --is-ancestor "$base" HEAD
git diff --check "$base" HEAD
python3.12 - <<'PY'
import re
import subprocess
base = "fe81ec41dd90b9dce14352c42d3d8bb001bb44d1"
allowed = re.compile(r"^(tutor/p06-6/[^/]+|docs/learner-state/p06/p06-6/[^/]+\.md|scripts/ci/run-p066-preflight\.sh|scripts/ci/run-validation\.sh|\.github/workflows/learner-validation\.yml|docs/learner-state/CI_VALIDATION_HARNESS\.md)$")
paths = subprocess.check_output(["git", "diff", "--name-only", base, "HEAD"], text=True).splitlines()
assert paths and all(allowed.fullmatch(p) for p in paths)
print("PASS P06.5 implementation, corpus and historical migrations preserved")
PY
python3.12 tutor/p06-6/test_capabilities.py
printf '%s\n' 'PASS capability preflight conformance'
