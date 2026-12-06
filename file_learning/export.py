"""Create a private, commit-pinned ZIP backup from an owned installation."""

import argparse
import json
import os
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from file_learning.github_worker import GitHub, command
from file_learning.records import validate_path
from file_learning.storage import require

SCOPES = {
    "learning": "progress/",
    "overview": "progress/analytics/overview.json",
    "receipts": "progress/receipts/",
}


def export_private(repository, scope, output, *, mode=None):
    metadata = json.loads(command(["gh", "api", f"repos/{repository}"]).stdout)
    resolved_mode = mode if mode is not None else ("private" if metadata.get("private") else "public_fork")
    store = GitHub(repository, metadata["id"], mode=resolved_mode)
    require(store.api_json("user")["id"] == metadata["owner"]["id"], "INSTALLATION_OWNER_REQUIRED")
    commit = store.head()
    selected = SCOPES[scope]
    result = BytesIO()
    with ZipFile(result, "w", compression=ZIP_DEFLATED) as target:
        if scope == "overview":
            raw = store.api(f"repos/{repository}/contents/{selected}?ref={commit}",
                            "-H", "Accept: application/vnd.github.raw+json")
            target.writestr(selected, raw)
        else:
            with ZipFile(BytesIO(store.api(f"repos/{repository}/zipball/{commit}"))) as source:
                paths = set()
                for entry in source.infolist():
                    if entry.is_dir():
                        continue
                    _, separator, path = entry.filename.partition("/")
                    require(separator, "UNEXPECTED_BACKUP_PATH")
                    validate_path(path)
                    require(path.startswith("progress/") and path not in paths
                            and (entry.external_attr >> 16) & 0o170000 != 0o120000,
                            "UNEXPECTED_BACKUP_PATH")
                    paths.add(path)
                    if path.startswith(selected):
                        target.writestr(path, source.read(entry))
    archive = result.getbuffer()
    with open(output, "xb", opener=lambda name, flags: os.open(name, flags, 0o600)) as stream:
        stream.write(archive)
    return {"commit": commit, "scope": scope, "bytes": len(archive)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository")
    parser.add_argument("scope", choices=SCOPES)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(export_private(args.repository, args.scope, args.output)))
