#!/usr/bin/env bash
set -euo pipefail
umask 077
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
base=c71aed1ab9731ba5dbbce919eee270ea88bdbd38
git merge-base --is-ancestor "$base" HEAD
git diff --check "$base" HEAD
python3.12 - <<'PY'
import ast
import pathlib
import re
import subprocess

base = "c71aed1ab9731ba5dbbce919eee270ea88bdbd38"
allowed = re.compile(r"^(scripts/ci/[^/]+|\.github/workflows/learner-validation\.yml|docs/learner-state/CI_VALIDATION_HARNESS\.md|docs/learner-state/p06/p06-5/[^/]+\.md|supabase/migrations/20261130105056_p06_5_u1_legacy_provenance\.sql|supabase/p06-5/replay\.sql|supabase/tests/run-p06-5\.sh)$")
paths = subprocess.check_output(["git", "diff", "--name-only", base, "HEAD"], text=True).splitlines()
assert paths and all(allowed.fullmatch(p) for p in paths)
for p in [*pathlib.Path("scripts/ci").glob("*.py"), *pathlib.Path("tutor/p06-5").glob("*.py"), pathlib.Path("supabase/tests/p06_5_submission.py"), pathlib.Path("supabase/tests/p06_5_challenge.py")]:
    ast.parse(p.read_text(), filename=str(p))
print("PASS protected R3 baseline paths and Python syntax")
PY
for file in scripts/ci/*.sh supabase/tests/run-p06-5.sh; do bash -n "$file"; done
printf '%s\n' 'PASS shell syntax and whitespace checks'
python3.12 -m pip install --disable-pip-version-check ruff==0.15.2 >/dev/null
python3.12 -m ruff check tutor/p06-5 supabase/tests/p06_5_submission.py supabase/tests/p06_5_challenge.py
printf '%s\n' 'PASS scoped runtime lint'
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
version=8.24.3
archive="gitleaks_${version}_linux_x64.tar.gz"
checksums="gitleaks_${version}_checksums.txt"
url="https://github.com/gitleaks/gitleaks/releases/download/v${version}"
curl --fail --silent --show-error --location "$url/$archive" -o "$tmp/$archive"
curl --fail --silent --show-error --location "$url/$checksums" -o "$tmp/$checksums"
(cd "$tmp"; grep -F " $archive" "$checksums" | sha256sum --check --strict; tar -xzf "$archive" gitleaks)
"$tmp/gitleaks" git --log-opts="$base..HEAD" --redact=100 --no-banner .
printf '%s\n' 'PASS scoped secret scan'
