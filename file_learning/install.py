"""One-time bootstrap for an empty, independently owned private GitHub repository."""

import argparse
import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from file_learning.github_worker import CONTENT_BRANCH, STATE_BRANCH, GitHub, command
from file_learning.records import canonical
from file_learning.storage import init_files, require
from file_learning.sync import SOURCE, UPSTREAM

WORKFLOW = ".github/workflows/ielts-file-learning.yml"


def git(*args, env=None, data=None):
    result = subprocess.run(["git", *args], env=env, input=data, capture_output=True, check=False)
    if result.returncode:
        raise ValueError(f"GIT_{args[0].upper().replace('-', '_')}_FAILED")
    return result.stdout.decode().strip()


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


def workflow_for(repository_id, timezone, maintenance):
    template = Path(__file__).with_name("installation.yml").read_text()
    schedule = (f"  schedule:\n    - cron: '15 0 * * *'\n      timezone: {json.dumps(timezone)}"
                if maintenance else "")
    return template.replace("__REPOSITORY_ID__", str(repository_id)).replace("__SCHEDULE__", schedule).encode()


def bootstrap(repository, source, timezone, *, maintenance=False):
    require(repository.lower() != UPSTREAM.lower(), "UPSTREAM_WRITE_DENIED")
    metadata = json.loads(command(["gh", "api", f"repos/{repository}"]).stdout)
    store = GitHub(repository, metadata["id"])
    owner = store.metadata["owner"]
    actor = store.api_json("user")
    require(owner["id"] == actor["id"] and owner["type"] == "User", "INSTALLATION_OWNER_REQUIRED")
    require(not json.loads(store.api(f"repos/{repository}/branches?per_page=1")), "INSTALLATION_NOT_EMPTY")
    approved = git("rev-parse", "--verify", "--end-of-options", f"{source}^{{commit}}")
    installation_id = str(uuid4())
    state = init_files(installation_id, timezone, maintenance=maintenance)
    workflow = workflow_for(metadata["id"], timezone, maintenance)
    installed_content = {SOURCE: canonical({
        "installation_id": installation_id, "upstream": UPSTREAM, "commit": approved,
    })}
    with TemporaryDirectory(prefix="ielts-install-") as temp:
        root = Path(temp)
        runtime = write_tree(root / "runtime", {WORKFLOW: workflow}, parent=approved, remove_workflows=True)
        runtime = git("commit-tree", runtime, "-p", approved, "-m", "Install protected IELTS runtime")
        content = write_tree(root / "content", installed_content, parent=approved, remove_workflows=True)
        content = git("commit-tree", content, "-p", approved, "-m", "Install pinned learning materials")
        state_tree = write_tree(root / "state", state)
        state_head = git("commit-tree", state_tree, "-m", "Initialize empty private progress")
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
