#!/usr/bin/env python3
"""Read-only installation checks. No secrets, provisioning or learner operations."""
import argparse
import json
import re
import shutil
import subprocess
import sys
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLIENTS = ("chatgpt", "gemini", "codex", "antigravity", "local")
REQUIRED = ("AGENTS.md", "TUTOR.md", "SETUP.md", "README.md",
            "supabase/config.jsonc", "supabase/p02/.env.example",
            "supabase/p02/compose.yaml", "supabase/tests/run-p02.sh",
            "pilot/chatgpt-issuer/package-lock.json",
            "pilot/chatgpt-issuer/native-requirements.txt",
            "pilot/chatgpt-issuer/R03_HOSTED_INTEGRATION.md",
            "pilot/chatgpt-issuer/R04_HOSTED_SAVE.md")
MIGRATIONS = (
    "20261129023954_p01_learner_state.sql",
    "20261129023956_p01_learner_access.sql",
    "20261129032900_p02_restricted_runtime.sql",
    "20261129092921_p03_progress_engine.sql",
    "20261129111842_p04_srs.sql",
    "20261129131702_p05_retrieval.sql",
    "20261130020501_p06_3_evidence.sql",
    "20261130025051_p06_4_save_authorization.sql",
    "20261130034706_p06_5_durable_submission.sql",
    "20261130060000_p06_5_r3_session_activity.sql",
    "20261130105056_p06_5_u1_legacy_provenance.sql",
)

def config_errors(cfg):
    if not isinstance(cfg, dict):
        return ["Config must be a JSON object."]
    errors = []
    if set(cfg) != {"project_ref", "supabase_url", "client", "migration_history"}:
        errors.append("Use only the four documented non-secret fields.")
    ref = cfg.get("project_ref")
    if not isinstance(ref, str) or not re.fullmatch(r"[a-z0-9]{20}", ref):
        errors.append("Set project_ref to the exact 20-character Dashboard project reference.")
    elif cfg.get("supabase_url") != "https://" + ref + ".supabase.co":
        errors.append("Set supabase_url to the exact HTTPS project URL matching project_ref (no trailing slash).")
    if cfg.get("client") not in CLIENTS:
        errors.append("Choose chatgpt, gemini, codex, antigravity or local.")
    if cfg.get("migration_history") not in ("blank", "existing", "unknown"):
        errors.append("Set migration_history to blank, existing or unknown after inspection.")
    return errors

def command(args):
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=15, check=False)
        return p.stdout.strip() if p.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None

def source_errors(root):
    errors = ["Missing repository file: " + f for f in REQUIRED if not (root / f).is_file()]
    found = {p.name for p in (root / "supabase/migrations").glob("*.sql")}
    for name in sorted(set(MIGRATIONS) - found):
        errors.append("Missing baseline migration: " + name)
    if found - set(MIGRATIONS):
        errors.append("New migration versions detected: update release inventory after integration review.")
    return errors

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def connectivity(cfg):
    # No API key, no credential forwarding, no redirects, no response body.
    opener = urllib.request.build_opener(NoRedirect(), urllib.request.ProxyHandler({}))
    try:
        with opener.open(cfg["supabase_url"] + "/auth/v1/health", timeout=8) as response:
            return 200 <= response.status < 300
    except urllib.error.HTTPError as error:
        return error.code in (401, 403)
    except (OSError, urllib.error.URLError):
        return False

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("local", "lab", "issuer", "hosted-plan"), default="local")
    parser.add_argument("--config", type=Path)
    parser.add_argument("--connectivity", action="store_true")
    args = parser.parse_args(argv)
    errors = source_errors(ROOT)
    if sys.version_info < (3, 9):
        errors.append("Install Python 3.9+ for preflight.")
    if not command(["git", "-C", str(ROOT), "rev-parse", "--verify", "HEAD"]):
        errors.append("Install Git and run inside an authorized repository checkout.")
    if args.mode == "lab":
        if sys.version_info[:2] != (3, 12) or unicodedata.unidata_version != "15.0.0":
            errors.append("Use CPython 3.12 with Unicode 15.0.0 for the existing lab.")
        if not shutil.which("bash"):
            errors.append("Install Bash (WSL/Linux recommended).")
        compose = command(["docker", "compose", "version", "--short"])
        if not compose or not re.match(r"^v?[2-9][0-9]*\.", compose):
            errors.append("Install Docker Compose v2+.")
        if command(["docker", "info", "--format", "{{.ServerVersion}}"]) is None:
            errors.append("Start Docker Engine and confirm current user can access it.")
    if args.mode == "issuer":
        version = command(["node", "--version"])
        if not version or not re.fullmatch(r"v\d+\.\d+\.\d+", version) or int(version.split(".")[0][1:]) < 22:
            errors.append("Install Node.js 22+ LTS.")
        if not command(["npm", "--version"]):
            errors.append("Install npm.")
    if args.mode != "hosted-plan" and (args.config or args.connectivity):
        errors.append("--config and --connectivity are only for hosted-plan.")
    cfg = None
    if args.mode == "hosted-plan":
        try:
            cfg = json.loads(args.config.read_text(encoding="utf-8")) if args.config else None
        except (OSError, UnicodeError, ValueError):
            errors.append("Cannot read valid JSON config; copy installation.example.json and fill non-secret fields.")
        errors.extend(config_errors(cfg))
    if errors:
        for error in errors:
            print("ERROR:", error, file=sys.stderr)
        return 2
    print("PASS repository and mode prerequisites")
    if args.mode == "hosted-plan":
        if args.connectivity:
            if not connectivity(cfg):
                print("ERROR: HTTPS health probe failed; check project status, network and exact URL.", file=sys.stderr)
                return 2
            print("PASS HTTPS reachability only (not authenticated)")
        print("BLOCKED: portable hosted provisioning and integrated acceptance are not qualified.")
        return 3
    return 0

if __name__ == "__main__":
    sys.exit(main())
