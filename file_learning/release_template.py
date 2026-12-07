"""Assemble and audit the clean canonical public production template artifact."""

import argparse
import json
import re
import shutil
import subprocess
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

from file_learning.records import canonical

ALLOWED_DIRS = (
    "agent-runtime",
    "file_learning",
    "knowledge",
    "principles",
    "rules",
)

ALLOWED_EXACT_FILES = (
    "SETUP.md",
    "ROADMAP.md",
    "curriculum/language_functions.json",
    "curriculum/topics.json",
    "curriculum/tracks.json",
)

EXCLUDED_FILE_LEARNING_FILES = frozenset({
    "TEMPLATE_README.md",
    "template_cleanliness.yml",
    "request_probe.yml",
})

FORBIDDEN_PREFIXES = (
    "progress/",
    "learner-config/",
    "library/private/",
    "supabase/",
    "cloud-runtime/",
    "pilot/",
    "docs/",
    "sources/",
    "tutor/",
    "release/",
    "scripts/",
)

FORBIDDEN_EXACT_PATHS = frozenset({
    "deployment-paths.txt",
    "manifest.json",
    "TUTOR.md",
    "AGENTS.md",
})

SECRET_PATTERNS = (
    re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bsk-[A-Za-z0-9]{24,}\b"),
)

PERSONAL_LEAK_MARKERS = (
    "0ffbe7f4-31d3-43f2-949d-864ee072c5d4",
    "ielts-file-final-qualification",
    "ielts-file-integration-synthetic",
)

# Deterministic synthetic test/engine modules that intentionally test historical patterns.
ALLOWED_PRIVATE_REF_MODULES = frozenset({
    "file_learning/assessment.py",
    "file_learning/github_worker.py",
    "file_learning/sync.py",
    "file_learning/sync_identity.py",
    "file_learning/release_template.py",
    "agent-runtime/assessment.json",
})


def sha256_bytes(raw):
    return sha256(raw).hexdigest()


def collect_allowlist_files(source_root):
    """Return sorted relative file paths permitted in the clean public template."""
    source_root = Path(source_root)
    selected = []
    for rel_dir in ALLOWED_DIRS:
        base = source_root / rel_dir
        if not base.is_dir():
            raise ValueError(f"MISSING_ALLOWLIST_DIR:{rel_dir}")
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(source_root).as_posix()
            if "__pycache__" in path.parts or path.suffix in (".pyc", ".pyo"):
                continue
            if rel_dir == "file_learning" and path.name in EXCLUDED_FILE_LEARNING_FILES:
                continue
            selected.append(rel)
    for rel in ALLOWED_EXACT_FILES:
        path = source_root / rel
        if not path.is_file():
            raise ValueError(f"MISSING_ALLOWLIST_FILE:{rel}")
        selected.append(rel)
    return sorted(set(selected))


def audit_tree(root):
    """Audit a release directory for forbidden paths, learner state, secrets, and personal leaks."""
    root = Path(root)
    violations = []
    files = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if rel.startswith(".git/"):
            continue
        if "__pycache__" in path.parts or path.suffix in (".pyc", ".pyo"):
            continue
        files.append(rel)
        if any(rel.startswith(prefix) for prefix in FORBIDDEN_PREFIXES):
            violations.append(f"FORBIDDEN_PREFIX:{rel}")
        if rel in FORBIDDEN_EXACT_PATHS:
            violations.append(f"FORBIDDEN_PATH:{rel}")
        raw = path.read_bytes()
        text = raw.decode("utf-8", errors="ignore")
        for pat in SECRET_PATTERNS:
            if pat.search(text):
                violations.append(f"SECRET_MATCH:{rel}:{pat.pattern}")
        if rel != "file_learning/release_template.py":
            for marker in PERSONAL_LEAK_MARKERS:
                if marker in text and not rel.startswith("file_learning/test_"):
                    violations.append(f"PERSONAL_LEAK:{rel}:{marker}")
            if ("library/private" in text
                    and not rel.startswith("file_learning/test_")
                    and rel not in ALLOWED_PRIVATE_REF_MODULES):
                violations.append(f"PRIVATE_CONTENT_REF:{rel}")
    # Verify required distributed artifacts exist.
    for required in (
        "README.md",
        "SETUP.md",
        "agent-runtime/PROJECT.md",
        "agent-runtime/core.md",
        "agent-runtime/router.json",
        "file_learning/github_worker.py",
        "file_learning/install.py",
        "file_learning/template.json",
        ".github/workflows/ielts-file-learning.yml",
    ):
        if not (root / required).is_file():
            violations.append(f"MISSING_REQUIRED:{required}")
    # Verify workflow safety: no pull_request_target, no hardcoded private repo ID.
    for wf in sorted((root / ".github/workflows").glob("*.yml")) if (root / ".github/workflows").is_dir() else []:
        rel = wf.relative_to(root).as_posix()
        text = wf.read_text(encoding="utf-8")
        if "pull_request_target" in text:
            violations.append(f"UNSAFE_WORKFLOW_TRIGGER:{rel}")
        if "__REPOSITORY_ID__" in text or "IELTS_FILE_INSTALLATION_ID" in text:
            violations.append(f"LEGACY_WORKFLOW_VARIABLE:{rel}")
    return {"clean": not violations, "file_count": len(files), "violations": violations}


def assemble_template(
    source_root,
    target_dir,
    *,
    template_repository,
    template_repository_id,
    source_commit,
    content_source_commit=None,
    release_tag="v1.0.0-public-fork-rc1",
    init_git=True,
):
    """Build a clean single-branch distribution directory/repository from the reviewed allowlist."""
    source_root = Path(source_root).resolve()
    target_dir = Path(target_dir).resolve()
    if target_dir.exists():
        shutil.rmtree(target_dir)
    target_dir.mkdir(parents=True)

    allowlisted = collect_allowlist_files(source_root)
    for rel in allowlisted:
        dest = target_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_root / rel, dest)

    # Stamp canonical template config.
    template_cfg = {
        "default_band_target": 7.5,
        "default_maintenance_authorized": True,
        "default_timezone": "UTC",
        "mode": "public_fork",
        "template_repository": template_repository,
        "template_repository_id": template_repository_id,
    }
    (target_dir / "file_learning/template.json").write_bytes(
        json.dumps(template_cfg, indent=2, sort_keys=True).encode("utf-8") + b"\n"
    )

    # Install distributed workflows.
    wf_dir = target_dir / ".github/workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_root / "file_learning/installation.yml", wf_dir / "ielts-file-learning.yml")
    shutil.copy2(source_root / "file_learning/template_cleanliness.yml", wf_dir / "template-cleanliness.yml")

    # Install user-facing README (parameterize template slug if synthetic).
    readme_text = (source_root / "file_learning/TEMPLATE_README.md").read_text(encoding="utf-8")
    if template_repository != "khanhpn308/just-ielts-template":
        readme_text = readme_text.replace("khanhpn308/just-ielts-template", template_repository)
    (target_dir / "README.md").write_text(readme_text, encoding="utf-8")

    # Parameterize runtime template slug for synthetic template testing if non-default.
    if template_repository != "khanhpn308/just-ielts-template":
        for rel in ("SETUP.md", "agent-runtime/PROJECT.md", "agent-runtime/core.md",
                    "agent-runtime/contracts/requests.md", "agent-runtime/contracts/sync.md"):
            p = target_dir / rel
            p.write_text(
                p.read_text(encoding="utf-8").replace("khanhpn308/just-ielts-template", template_repository),
                encoding="utf-8",
            )

    # Audit before manifest generation.
    audit = audit_tree(target_dir)
    if not audit["clean"]:
        raise ValueError(f"TEMPLATE_AUDIT_FAILED:{audit['violations']}")

    # Generate deterministic release manifest.
    file_entries = []
    for path in sorted(target_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(target_dir).as_posix()
        if rel.startswith(".git/"):
            continue
        raw = path.read_bytes()
        file_entries.append({"path": rel, "bytes": len(raw), "sha256": sha256_bytes(raw)})

    manifest = {
        "schema": "just-ielts-production-release-manifest-v1",
        "release_tag": release_tag,
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "template_repository": template_repository,
        "template_repository_id": template_repository_id,
        "source_development_repository": "khanhpn308/just_ielts_learning",
        "source_development_commit": source_commit,
        "content_source_commit": content_source_commit or source_commit,
        "allowed_directories": list(ALLOWED_DIRS),
        "allowed_exact_files": list(ALLOWED_EXACT_FILES),
        "excluded_categories": [
            "learning-state branch",
            "learning-content branch",
            "progress/** and learner-config/**",
            "private third-party textbook and exam extractions (unapproved for public redistribution)",
            "private processing manifests (deployment-paths.txt, manifest.json)",
            "development-only directories (supabase, cloud-runtime, pilot, docs, sources, tutor)",
            "credentials, personal installation IDs, synthetic qualification histories",
        ],
        "file_count": len(file_entries),
        "total_bytes": sum(e["bytes"] for e in file_entries),
        "tree_digest": sha256_bytes(canonical(file_entries)),
        "files": file_entries,
    }
    (target_dir / "PRODUCTION_RELEASE_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    # Re-audit with manifest included.
    final_audit = audit_tree(target_dir)
    if not final_audit["clean"]:
        raise ValueError(f"TEMPLATE_AUDIT_FAILED:{final_audit['violations']}")

    commit_sha = None
    if init_git:
        env = {
            "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
            "HOME": str(target_dir),
            "GIT_AUTHOR_NAME": "JUST IELTS Release",
            "GIT_AUTHOR_EMAIL": "release@just-ielts.local",
            "GIT_COMMITTER_NAME": "JUST IELTS Release",
            "GIT_COMMITTER_EMAIL": "release@just-ielts.local",
        }
        subprocess.run(["git", "init", "-b", "main"], cwd=target_dir, env=env, check=True, capture_output=True)
        subprocess.run(["git", "add", "."], cwd=target_dir, env=env, check=True, capture_output=True)
        subprocess.run(
            ["git", "commit", "-m", f"Release JUST IELTS public template ({release_tag})"],
            cwd=target_dir, env=env, check=True, capture_output=True,
        )
        commit_sha = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=target_dir, env=env, check=True, capture_output=True, text=True
        ).stdout.strip()

    return {"audit": final_audit, "manifest": manifest, "commit_sha": commit_sha}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit-dir", type=Path)
    parser.add_argument("--assemble-to", type=Path)
    parser.add_argument("--source-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--template-repo", default="khanhpn308/just-ielts-template")
    parser.add_argument("--template-repo-id", type=int, default=None)
    parser.add_argument("--source-commit", default="0" * 40)
    parser.add_argument("--release-tag", default="v1.0.0-public-fork-rc1")
    parser.add_argument("--no-git", action="store_true")
    args = parser.parse_args()
    if args.audit_dir is not None:
        report = audit_tree(args.audit_dir)
        print(json.dumps(report, indent=2, sort_keys=True))
        raise SystemExit(0 if report["clean"] else 1)
    if args.assemble_to is not None:
        res = assemble_template(
            args.source_root,
            args.assemble_to,
            template_repository=args.template_repo,
            template_repository_id=args.template_repo_id,
            source_commit=args.source_commit,
            release_tag=args.release_tag,
            init_git=not args.no_git,
        )
        print(json.dumps({
            "clean": res["audit"]["clean"],
            "file_count": res["manifest"]["file_count"],
            "total_bytes": res["manifest"]["total_bytes"],
            "tree_digest": res["manifest"]["tree_digest"],
            "commit_sha": res["commit_sha"],
        }, indent=2, sort_keys=True))
        return
    parser.error("Provide --audit-dir or --assemble-to")


if __name__ == "__main__":
    main()
