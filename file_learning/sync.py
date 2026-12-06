"""Explicit upstream synchronization of reviewed, data-only repository paths."""

import re
from hashlib import sha1
from urllib.parse import quote

from file_learning.records import canonical, parse_object, validate_path
from file_learning.sync_identity import kind_for, review

SOURCE = "learner-config/source.json"
UPSTREAM = "khanhpn308/just-ielts-template"
LEGACY_UPSTREAM = "khanhpn308/just_ielts_learning"
DATA_PATH = re.compile(
    r"(?:knowledge/|curriculum/|indexes/(?!request_router\.json$)|principles/|"
    r"library/private/knowledge/|library/private/staging/(?:normalized|reading_reconstruction)/)"
    r".+\.(?:jsonl?|md|png|jpe?g|webp)"
)
COMMIT = re.compile(r"[a-f0-9]{40}")


def permitted(path):
    validate_path(path)
    return DATA_PATH.fullmatch(path) is not None


def plan_changes(old_tree, new_tree):
    changed = {}
    excluded = 0
    for path in sorted(old_tree.keys() | new_tree.keys()):
        validate_path(path)
        old, new = old_tree.get(path), new_tree.get(path)
        if old == new:
            continue
        if not permitted(path):
            excluded += 1
            continue
        if new is not None and new["mode"] != "100644":
            raise ValueError("UPSTREAM_FILE_MODE_DENIED")
        changed[path] = new
    return changed, excluded


def _remote_tree(store, repository, commit):
    raw = store.api_json(f"repos/{repository}/git/trees/{commit}?recursive=1")
    if raw["truncated"] is not False:
        raise ValueError("UPSTREAM_TREE_INCOMPLETE")
    return {entry["path"]: {"mode": entry["mode"], "sha": entry["sha"], "size": entry.get("size")}
            for entry in raw["tree"] if entry["type"] != "tree"}


def sync(store, branch, operation, payload, installation_id, *, upstream=None, template_repository_id=None):
    if branch != "learning-content":
        raise ValueError("CONTENT_BRANCH_REQUIRED")
    expected_upstream = upstream or UPSTREAM
    if getattr(store, "repository", "").lower() == expected_upstream.lower():
        raise ValueError("TEMPLATE_WRITE_DENIED")
    if template_repository_id is not None:
        upstream_meta = store.api_json(f"repos/{expected_upstream}")
        if (upstream_meta.get("id") != template_repository_id
                or upstream_meta.get("full_name", "").lower() != expected_upstream.lower()):
            raise ValueError("UPSTREAM_IDENTITY_MISMATCH")
    head = store.ref(branch)["object"]["sha"]
    config = parse_object(store.read(head, SOURCE), max_bytes=4096)
    if config["installation_id"] != installation_id or config["upstream"].lower() != expected_upstream.lower():
        raise ValueError("UPSTREAM_INSTALLATION_SCOPE")
    if (template_repository_id is not None and "template_repository_id" in config
            and config["template_repository_id"] != template_repository_id):
        raise ValueError("UPSTREAM_INSTALLATION_SCOPE")
    old = config["commit"]
    if operation == "sync_preview":
        candidate = store.api_json(f"repos/{expected_upstream}/commits/main")["sha"]
    else:
        candidate = payload["upstream_commit"]
        if payload["content_head"] != head:
            raise ValueError("STALE_CONTENT_HEAD")
    if not (COMMIT.fullmatch(old) and COMMIT.fullmatch(candidate)):
        raise ValueError("INVALID_UPSTREAM_REF")
    if old == candidate:
        return {"status": "UP_TO_DATE", "commit": head, "installed_upstream": old}
    previous = _remote_tree(store, expected_upstream, old)
    proposed = _remote_tree(store, expected_upstream, candidate)
    changed, excluded = plan_changes(previous, proposed)
    report = {"content_head": head, "upstream_commit": candidate,
              "changed": len(changed), "excluded": excluded, "sample_paths": list(changed)[:20]}
    if len(changed) > 500 or sum(item["size"] or 0 for item in changed.values() if item) > 4_000_000:
        raise ValueError("UPSTREAM_BATCH_REVIEW_REQUIRED")
    cache = {}
    def read_new(path):
        if path not in cache:
            blob = changed[path]
            route = f"repos/{expected_upstream}/contents/{quote(path, safe='/')}?ref={candidate}"
            actual = store.api(route, "-H", "Accept: application/vnd.github.raw+json")
            if sha1(f"blob {len(actual)}\0".encode() + actual).hexdigest() != blob["sha"]:
                raise ValueError("UPSTREAM_BLOB_INTEGRITY")
            cache[path] = actual
        return cache[path]
    def read_old(path):
        raw = store.read(head, path, optional=True)
        if raw is None and path in previous and kind_for(path):
            raise ValueError("INSTALLED_IDENTITY_SOURCE_MISSING")
        return raw
    report["identity_review"] = review(changed, read_old, read_new)
    if operation == "sync_preview":
        return {"status": "PREVIEW", **report}
    if report["identity_review"]["review_required"]:
        return {"status": "NOT_SAVED", "code": "KNOWLEDGE_IDENTITY_REVIEW_REQUIRED", **report}
    additions = {path: read_new(path) for path, blob in changed.items() if blob is not None}
    deletions = [path for path, blob in changed.items() if blob is None]
    additions[SOURCE] = canonical({**config, "commit": candidate})
    published = store._publish(branch, head, additions, deletions, "Install reviewed IELTS learning materials")
    if parse_object(store.read(published, SOURCE), max_bytes=4096)["commit"] != candidate:
        raise ValueError("PUBLICATION_UNCERTAIN")
    return {"status": "SYNCED", "commit": published, **report}
