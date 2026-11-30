#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
export PYTHONDONTWRITEBYTECODE=1
python3.12 tutor/p06-2/conformance.py
python3.12 tutor/p06-2/challenge.py
case ${1:-} in
  '') ;;
  --mcp) P06_TUTOR=1 bash supabase/tests/run-p05.sh --mcp ;;
  *) exit 2 ;;
esac
