"""Create a private, commit-pinned ZIP backup from an owned installation."""

import argparse
import json
import os
from pathlib import Path

from file_learning.github_worker import GitHub, command
from file_learning.storage import require

SCOPES = {
    "learning": "progress/",
    "overview": "progress/analytics/overview.json",
    "receipts": "progress/receipts/",
}


def export_private(repository, scope, output):
    metadata = json.loads(command(["gh", "api", f"repos/{repository}"]).stdout)
    store = GitHub(repository, metadata["id"])
    require(store.api_json("user")["id"] == metadata["owner"]["id"], "INSTALLATION_OWNER_REQUIRED")
    commit = store.head()
    store._fetch(commit)
    result = command(["git", "archive", "--format=zip", commit, "--", SCOPES[scope]])
    require(not result.returncode, "EXPORT_SCOPE_UNAVAILABLE")
    with open(output, "xb", opener=lambda name, flags: os.open(name, flags, 0o600)) as stream:
        stream.write(result.stdout)
    return {"commit": commit, "scope": scope, "bytes": len(result.stdout)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository")
    parser.add_argument("scope", choices=SCOPES)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(export_private(args.repository, args.scope, args.output)))
