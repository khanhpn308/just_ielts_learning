"""Fork-aware automatic first-use initialization and legacy private repository bootstrap."""

import argparse
import json
import os
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from file_learning.indexes import FAMILIES
from file_learning.records import STATE_DOCUMENTS, canonical, digest, parse_object
from file_learning.storage import (
    ACTIVE,
    CHECKPOINT,
    MANIFEST,
    OVERVIEW,
    PROFILE,
    fields,
    init_files,
    record,
    require,
    uuid_string,
)
from file_learning.sync import LEGACY_UPSTREAM, SOURCE, UPSTREAM

WORKFLOW = ".github/workflows/ielts-file-learning.yml"
CONTENT_BRANCH = "learning-content"
STATE_BRANCH = "learning-state"
SHA = re.compile(r"[a-f0-9]{40}")


def git(*args, env=None, data=None):
    result = subprocess.run(["git", *args], env=env, input=data, capture_output=True, check=False)
    if result.returncode:
        raise ValueError(f"GIT_{args[0].upper().replace('-', '_')}_FAILED")
    return result.stdout.decode().strip()


def commit_env():
    return {
        **os.environ,
        "GIT_AUTHOR_NAME": os.environ.get("GIT_AUTHOR_NAME", "github-actions[bot]"),
        "GIT_AUTHOR_EMAIL": os.environ.get(
            "GIT_AUTHOR_EMAIL", "41898282+github-actions[bot]@users.noreply.github.com"
        ),
        "GIT_COMMITTER_NAME": os.environ.get("GIT_COMMITTER_NAME", "github-actions[bot]"),
        "GIT_COMMITTER_EMAIL": os.environ.get(
            "GIT_COMMITTER_EMAIL", "41898282+github-actions[bot]@users.noreply.github.com"
        ),
    }


def write_tree(index_path, files, *, parent=None, remove_workflows=False):
    env = {**os.environ, "GIT_INDEX_FILE": str(index_path)}
    if parent is not None:
        git("read-tree", parent, env=env)
    if remove_workflows:
        paths = git("ls-files", ".github/workflows/", env=env).splitlines()
        if paths:
            git("update-index", "--force-remove", "--", *paths, env=env)
    for path, body in files.items():
        blob = git("hash-object", "-w", "--stdin", data=body)
        git("update-index", "--add", "--cacheinfo", f"100644,{blob},{path}", env=env)
    return git("write-tree", env=env)


def _validate_init_options(payload, defaults):
    timezone = payload["timezone"] if payload["timezone"] is not None else defaults["default_timezone"]
    band_target = payload["band_target"] if payload["band_target"] is not None else defaults["default_band_target"]
    maintenance = (
        payload["maintenance_authorized"]
        if payload["maintenance_authorized"] is not None
        else defaults["default_maintenance_authorized"]
    )
    require(isinstance(timezone, str) and 1 <= len(timezone) <= 128, "INVALID_INITIALIZATION_PROFILE")
    try:
        ZoneInfo(timezone)
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError("INVALID_INITIALIZATION_PROFILE") from None
    require(
        type(band_target) in (int, float) and not isinstance(band_target, bool) and 0 < band_target <= 9,
        "INVALID_INITIALIZATION_PROFILE",
    )
    require(type(maintenance) is bool, "INVALID_INITIALIZATION_PROFILE")
    return timezone, float(band_target), maintenance


def authorize_initialize(request, store):
    """Validate an owner-authorized first-use initialization request for a public fork."""
    require(getattr(store, "mode", None) == "public_fork", "UNSUPPORTED_OPERATION")
    fields(request, "operation payload approved_digest")
    require(request["operation"] == "initialize", "UNSUPPORTED_OPERATION")
    payload = request["payload"]
    fields(
        payload,
        "repository_id template_repository_id source_commit request_id timezone band_target maintenance_authorized",
    )
    require(request["approved_digest"] == digest(payload), "APPROVAL_MISMATCH")
    cfg = store.template_config
    template_id = cfg["template_repository_id"]
    require(type(template_id) is int and template_id > 0, "TEMPLATE_IDENTITY_UNCONFIGURED")
    require(store.metadata["id"] != template_id, "TEMPLATE_WRITE_DENIED")
    require(type(payload["repository_id"]) is int and payload["repository_id"] == store.metadata["id"],
            "REPOSITORY_ID_MISMATCH")
    require(
        type(payload["template_repository_id"]) is int and payload["template_repository_id"] == template_id,
        "APPROVED_TEMPLATE_PARENT_REQUIRED",
    )
    require(isinstance(payload["source_commit"], str) and SHA.fullmatch(payload["source_commit"]),
            "INVALID_SOURCE_COMMIT")
    require(uuid_string(payload["request_id"]), "INVALID_REQUEST_ID")
    UUID(payload["request_id"])
    _validate_init_options(payload, cfg)
    return "initialize", payload


def _read_existing_state(store, state_head):
    manifest = record(store, state_head, MANIFEST)
    profile = record(store, state_head, PROFILE)
    require(
        STATE_DOCUMENTS["manifest"].is_valid(manifest)
        and set(manifest["indexes"]) == set(FAMILIES)
        and STATE_DOCUMENTS["profile"].is_valid(profile)
        and profile["installation_id"] == manifest["installation_id"],
        "INCOMPATIBLE_INSTALLATION_STATE",
    )
    return manifest, profile


def _read_existing_content(store, content_head, expected_upstream, expected_template_id):
    raw = store.read(content_head, SOURCE, optional=True)
    require(raw is not None, "INCOMPATIBLE_INSTALLATION_STATE")
    config = parse_object(raw, max_bytes=4096)
    require(
        uuid_string(config.get("installation_id"))
        and isinstance(config.get("upstream"), str)
        and config["upstream"].lower() == expected_upstream.lower()
        and isinstance(config.get("commit"), str)
        and SHA.fullmatch(config["commit"]) is not None,
        "INCOMPATIBLE_INSTALLATION_STATE",
    )
    if "template_repository_id" in config:
        require(config["template_repository_id"] == expected_template_id, "INCOMPATIBLE_INSTALLATION_STATE")
    return config


def _verify_both_branches(store, content_head, state_head, expected_upstream, expected_template_id,
                          *, expected_installation_id=None, expect_empty=False):
    manifest, profile = _read_existing_state(store, state_head)
    source = _read_existing_content(store, content_head, expected_upstream, expected_template_id)
    require(source["installation_id"] == manifest["installation_id"], "INCOMPATIBLE_INSTALLATION_STATE")
    if expected_installation_id is not None:
        require(manifest["installation_id"] == expected_installation_id, "INSTALLATION_READBACK_UNCERTAIN")
    if expect_empty:
        active = record(store, state_head, ACTIVE)
        checkpoint = record(store, state_head, CHECKPOINT)
        overview = record(store, state_head, OVERVIEW)
        require(
            manifest["revision"] == 0
            and manifest["sequence"] == 0
            and manifest["last_save"] is None
            and active == {"session": None}
            and checkpoint == {"checkpoint": None}
            and overview is not None
            and overview.get("current") is None,
            "INSTALLATION_READBACK_UNCERTAIN",
        )
    return manifest, profile, source


def initialize_fork(store, payload):
    """Idempotently and atomically initialize learning-content and learning-state inside a public fork."""
    cfg = store.template_config
    template_repo = cfg["template_repository"]
    template_id = cfg["template_repository_id"]
    require(
        store.repository.lower() != template_repo.lower() and store.metadata["id"] != template_id,
        "TEMPLATE_WRITE_DENIED",
    )
    timezone, band_target, maintenance = _validate_init_options(payload, cfg)
    source_commit = payload["source_commit"]

    for attempt in range(2):
        content_ref = store.ref(CONTENT_BRANCH, optional=True)
        state_ref = store.ref(STATE_BRANCH, optional=True)

        # Case 2: Both branches already exist -> validate and preserve existing installation identity & progress.
        if content_ref is not None and state_ref is not None:
            content_head = content_ref["object"]["sha"]
            state_head = state_ref["object"]["sha"]
            manifest, _, _ = _verify_both_branches(
                store, content_head, state_head, template_repo, template_id
            )
            return {
                "status": "ALREADY_INITIALIZED",
                "installation_id": manifest["installation_id"],
                "content_commit": content_head,
                "state_commit": state_head,
                "revision": manifest["revision"],
                "sequence": manifest["sequence"],
                "commit": state_head,
            }

        # Partial or fresh initialization requires verified template source_commit.
        default_head = store.ref(store.metadata["default_branch"])["object"]["sha"]
        if store.metadata.get("fork") is True:
            require(source_commit == default_head, "SOURCE_COMMIT_MISMATCH")
            store.verify_template_commit(source_commit)
            base_commit = source_commit
        else:
            # The approved source must be a canonical template commit, not the
            # independent root commit produced by GitHub's Use this template.
            template_tree = store.verify_template_commit(source_commit)
            local_tree = store.commit_tree(default_head)
            require(template_tree is not None and local_tree == template_tree, "SOURCE_COMMIT_MISMATCH")
            base_commit = default_head

        # Case 3: learning-state exists, learning-content missing -> recover preserving state installation_id.
        if state_ref is not None and content_ref is None:
            state_head = state_ref["object"]["sha"]
            try:
                manifest, _ = _read_existing_state(store, state_head)
            except ValueError:
                raise ValueError("PARTIAL_INITIALIZATION_INVALID_STATE") from None
            installation_id = manifest["installation_id"]
            content_extra = {
                SOURCE: canonical({
                    "installation_id": installation_id,
                    "upstream": template_repo,
                    "template_repository_id": template_id,
                    "commit": source_commit,
                })
            }
            try:
                created = store.create_initial_branches(
                    base_commit, content_extra, None, create_content=True, create_state=False
                )
            except ValueError as exc:
                if str(exc) == "BRANCH_EXISTS_RACE" and attempt == 0:
                    continue
                raise
            content_head = created[CONTENT_BRANCH]
            verified_content = store.ref(CONTENT_BRANCH)["object"]["sha"]
            verified_state = store.ref(STATE_BRANCH)["object"]["sha"]
            require(verified_content == content_head and verified_state == state_head,
                    "INSTALLATION_READBACK_UNCERTAIN")
            manifest, _, _ = _verify_both_branches(
                store, verified_content, verified_state, template_repo, template_id,
                expected_installation_id=installation_id,
            )
            return {
                "status": "INITIALIZED",
                "recovered": True,
                "installation_id": installation_id,
                "content_commit": verified_content,
                "state_commit": verified_state,
                "revision": manifest["revision"],
                "sequence": manifest["sequence"],
                "commit": verified_state,
            }

        # Case 4: learning-content exists, learning-state missing -> recover preserving content installation_id.
        if content_ref is not None and state_ref is None:
            content_head = content_ref["object"]["sha"]
            try:
                source = _read_existing_content(store, content_head, template_repo, template_id)
            except ValueError:
                raise ValueError("PARTIAL_INITIALIZATION_INVALID_CONTENT") from None
            installation_id = source["installation_id"]
            state_files = init_files(installation_id, timezone, maintenance=maintenance, target=band_target)
            try:
                created = store.create_initial_branches(
                    base_commit, None, state_files, create_content=False, create_state=True
                )
            except ValueError as exc:
                if str(exc) == "BRANCH_EXISTS_RACE" and attempt == 0:
                    continue
                raise
            state_head = created[STATE_BRANCH]
            verified_content = store.ref(CONTENT_BRANCH)["object"]["sha"]
            verified_state = store.ref(STATE_BRANCH)["object"]["sha"]
            require(verified_content == content_head and verified_state == state_head,
                    "INSTALLATION_READBACK_UNCERTAIN")
            manifest, _, _ = _verify_both_branches(
                store, verified_content, verified_state, template_repo, template_id,
                expected_installation_id=installation_id, expect_empty=True,
            )
            return {
                "status": "INITIALIZED",
                "recovered": True,
                "installation_id": installation_id,
                "content_commit": verified_content,
                "state_commit": verified_state,
                "revision": manifest["revision"],
                "sequence": manifest["sequence"],
                "commit": verified_state,
            }

        # Case 1: Fresh fork -> generate fresh UUIDv4 and atomically push both branches.
        installation_id = str(uuid4())
        state_files = init_files(installation_id, timezone, maintenance=maintenance, target=band_target)
        content_extra = {
            SOURCE: canonical({
                "installation_id": installation_id,
                "upstream": template_repo,
                "template_repository_id": template_id,
                "commit": source_commit,
            })
        }
        try:
            created = store.create_initial_branches(
                base_commit, content_extra, state_files, create_content=True, create_state=True
            )
        except ValueError as exc:
            if str(exc) == "BRANCH_EXISTS_RACE" and attempt == 0:
                continue
            raise
        verified_content = store.ref(CONTENT_BRANCH)["object"]["sha"]
        verified_state = store.ref(STATE_BRANCH)["object"]["sha"]
        require(
            verified_content == created[CONTENT_BRANCH] and verified_state == created[STATE_BRANCH],
            "INSTALLATION_READBACK_UNCERTAIN",
        )
        manifest, _, _ = _verify_both_branches(
            store, verified_content, verified_state, template_repo, template_id,
            expected_installation_id=installation_id, expect_empty=True,
        )
        return {
            "status": "INITIALIZED",
            "recovered": False,
            "installation_id": installation_id,
            "content_commit": verified_content,
            "state_commit": verified_state,
            "revision": manifest["revision"],
            "sequence": manifest["sequence"],
            "commit": verified_state,
        }

    raise ValueError("INITIALIZATION_CONFLICT")


def workflow_for(repository_id=None, timezone="UTC", maintenance=True):
    """Return the distributed fork-aware workflow bytes."""
    return Path(__file__).with_name("installation.yml").read_bytes()


def bootstrap(repository, source, timezone, *, maintenance=False):
    """Legacy one-time CLI bootstrap retained only for historical private-mode installations."""
    from file_learning.github_worker import GitHub, command

    require(repository.lower() not in (UPSTREAM.lower(), LEGACY_UPSTREAM.lower()), "UPSTREAM_WRITE_DENIED")
    metadata = json.loads(command(["gh", "api", f"repos/{repository}"]).stdout)
    store = GitHub(repository, metadata["id"], mode="private")
    owner = store.metadata["owner"]
    actor = store.api_json("user")
    require(owner["id"] == actor["id"] and owner["type"] == "User", "INSTALLATION_OWNER_REQUIRED")
    require(not json.loads(store.api(f"repos/{repository}/branches?per_page=1")), "INSTALLATION_NOT_EMPTY")
    approved = git("rev-parse", "--verify", "--end-of-options", f"{source}^{{commit}}")
    installation_id = str(uuid4())
    state = init_files(installation_id, timezone, maintenance=maintenance)
    workflow = workflow_for(metadata["id"], timezone, maintenance)
    installed_content = {SOURCE: canonical({
        "installation_id": installation_id, "upstream": LEGACY_UPSTREAM, "commit": approved,
    })}
    cenv = commit_env()
    with TemporaryDirectory(prefix="ielts-install-") as temp:
        root = Path(temp)
        runtime = write_tree(root / "runtime", {WORKFLOW: workflow}, parent=approved, remove_workflows=True)
        runtime = git("commit-tree", runtime, "-p", approved, "-m", "Install protected IELTS runtime", env=cenv)
        content = write_tree(root / "content", installed_content, parent=approved, remove_workflows=True)
        content = git("commit-tree", content, "-p", approved, "-m", "Install pinned learning materials", env=cenv)
        state_tree = write_tree(root / "state", state)
        state_head = git("commit-tree", state_tree, "-m", "Initialize empty private progress", env=cenv)
    outcome = command(["gh", "variable", "set", "IELTS_FILE_INSTALLATION_ID", "--repo", repository,
                       "--body", installation_id])
    require(not outcome.returncode, "INSTALLATION_VARIABLE_FAILED")
    git("-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential",
        "push", "--atomic", f"https://github.com/{repository}.git",
        f"{runtime}:refs/heads/main", f"{content}:refs/heads/{CONTENT_BRANCH}",
        f"{state_head}:refs/heads/{STATE_BRANCH}")
    verified = {"main": runtime, CONTENT_BRANCH: content, STATE_BRANCH: state_head}
    require(all(store.ref(branch)["object"]["sha"] == sha for branch, sha in verified.items()),
            "INSTALLATION_READBACK_UNCERTAIN")
    require(store.api_json(f"repos/{repository}")["private"] is True, "PRIVATE_INSTALLATION_REQUIRED")
    return {"repository": repository, "installation_id": installation_id, "commits": verified}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository")
    parser.add_argument("--source", required=True)
    parser.add_argument("--timezone", required=True)
    parser.add_argument("--authorize-maintenance", action="store_true")
    args = parser.parse_args()
    print(json.dumps(bootstrap(args.repository, args.source, args.timezone,
                               maintenance=args.authorize_maintenance)))
