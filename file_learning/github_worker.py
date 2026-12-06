"""Private GitHub Issue worker. The event commit supplies all executable code."""

import base64
import json
import os
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from time import monotonic
from urllib.parse import quote

from file_learning.records import SaveShapeError, canonical, digest, parse_object, validate_path
from file_learning.storage import MAX_FILE, MAX_ISSUE, authorize, maintain, process, require
from file_learning.transport import BRANCH_REQUEST, RECOVERABLE, prior_terminal, retry_digest, transport_status
from file_learning.sync import sync

REQUEST_TITLE = "IELTS learning request"
STATE_BRANCH = "learning-state"
CONTENT_BRANCH = "learning-content"
SHA = re.compile(r"[a-f0-9]{40}")
REPO = re.compile(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+")


def provider_stale(output):
    try:
        errors = json.loads(output).get("errors", [])
    except (AttributeError, ValueError):
        return False
    return any(
        error.get("path") == ["createCommitOnBranch"] and (
            error.get("type") == "STALE_DATA"
            or re.fullmatch(r"is at [0-9a-f]{40} but expected [0-9a-f]{40}", error.get("message", ""))
        )
        for error in errors
    )


def command(args, input_data=None, *, timeout=60):
    try:
        return subprocess.run(args, input=input_data, capture_output=True, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired):
        raise ValueError("GITHUB_UNCERTAIN") from None


class GitHub:
    def __init__(self, repository, repository_id):
        require(REPO.fullmatch(repository), "INVALID_REPOSITORY")
        self.repository = repository
        self.metrics = {"github_calls": 0, "git_fetches": 0}
        self.known = set()
        self.sources = set()
        self._batch = None
        self.metadata = self.api_json(f"repos/{repository}")
        require(self.metadata["id"] == repository_id and self.metadata["private"] is True
                and self.metadata["fork"] is False, "PRIVATE_INSTALLATION_REQUIRED")

    def api(self, path, *args, data=None, optional=False):
        self.metrics["github_calls"] += 1
        result = command(["gh", "api", path, *args], canonical(data) if data is not None else None)
        if result.returncode:
            if optional and b"(HTTP 404)" in result.stderr:
                return None
            if path == "graphql" and provider_stale(result.stdout):
                raise ValueError("STALE_HEAD")
            raise ValueError("GITHUB_UNCERTAIN")
        return result.stdout

    def api_json(self, path, *args, data=None):
        return parse_object(self.api(path, *args, data=data), max_bytes=16 * 1024 * 1024)

    def ref(self, branch):
        return self.api_json(f"repos/{self.repository}/git/ref/heads/{branch}")

    def head(self):
        return self.ref(STATE_BRANCH)["object"]["sha"]

    def _close_batch(self):
        proc, self._batch = self._batch, None
        if proc is not None:
            try:
                proc.stdin.close()
                proc.wait(timeout=5)
            except (OSError, subprocess.SubprocessError):
                proc.kill()

    def __del__(self):
        try:
            self._close_batch()
        except Exception:
            pass

    def _fetch(self, commit):
        require(isinstance(commit, str) and SHA.fullmatch(commit), "INVALID_COMMIT")
        if commit not in self.known:
            args = ["git", "-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential",
                    "fetch", "--no-tags", "--depth=1", f"https://github.com/{self.repository}.git", commit]
            require(not command(args).returncode, "GITHUB_UNCERTAIN")
            self._close_batch()
            self.metrics["git_fetches"] += 1
            self.known.add(commit)

    def read(self, head, path, *, optional=False):
        validate_path(path)
        self._fetch(head)
        if self._batch is None or self._batch.poll() is not None:
            self._batch = subprocess.Popen(["git", "cat-file", "--batch"],
                                           stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        try:
            self._batch.stdin.write(f"{head}:{path}\n".encode("utf-8"))
            self._batch.stdin.flush()
            header = self._batch.stdout.readline()
        except OSError:
            self._close_batch()
            raise ValueError("PINNED_FILE_UNAVAILABLE") from None
        if not header:
            self._close_batch()
            raise ValueError("PINNED_FILE_UNAVAILABLE")
        parts = header.decode("utf-8", errors="replace").rstrip("\n").split()
        if len(parts) >= 2 and parts[-1] == "missing":
            if optional:
                return None
            raise ValueError("PINNED_FILE_UNAVAILABLE")
        if len(parts) != 3 or parts[1] != "blob":
            self._close_batch()
            raise ValueError("PINNED_FILE_UNAVAILABLE")
        size = int(parts[2])
        body = self._batch.stdout.read(size)
        newline = self._batch.stdout.read(1)
        require(len(body) == size and newline == b"\n", "PINNED_FILE_UNAVAILABLE")
        return body

    def read_at_path(self, path, commit):
        return self.read(commit, path)

    def paths(self, head, prefix):
        self._fetch(head)
        result = command(["git", "ls-tree", "-r", "--full-tree", "-z", head, "--", prefix])
        require(not result.returncode, "PINNED_TREE_UNAVAILABLE")
        paths = []
        for row in result.stdout.decode().split("\0"):
            if not row:
                continue
            metadata, path = row.split("\t", 1)
            require(metadata.startswith("100644 blob "), "UNSUPPORTED_STATE_FILE_MODE")
            validate_path(path)
            paths.append(path)
        return sorted(paths)

    def verify_source(self, source):
        repository, commit, path = (source[key] for key in ("repository", "commit", "path"))
        require(repository == self.repository and SHA.fullmatch(commit), "SOURCE_REPO_SCOPE")
        validate_path(path)
        require(path.startswith(("knowledge/", "library/private/", "curriculum/", "principles/",
                                 "agent-runtime/", "rules/")), "SOURCE_PATH_SCOPE")
        binding = (path, commit)
        if binding not in self.sources:
            # Use the private copy of the immutable source. Saves perform no upstream check.
            route = f"repos/{self.repository}/contents/{quote(path, safe='/')}?ref={commit}"
            metadata = self.api_json(route)
            require(metadata["type"] == "file", "SOURCE_PATH_SCOPE")
            self.sources.add(binding)

    def read_assessment_source(self, source):
        """Use only an installed content ancestor, never an arbitrary test ref."""
        self.verify_source(source)
        if not hasattr(self, "_assessment_content_head"):
            self._assessment_content_head = self.ref(CONTENT_BRANCH)["object"]["sha"]
        head = self._assessment_content_head
        commit = source["commit"]
        if commit != head:
            comparison = self.api_json(f"repos/{self.repository}/compare/{commit}...{head}")
            require(comparison["status"] in ("ahead", "identical"), "ASSESSMENT_CONTENT_SCOPE")
        return parse_object(self.read(commit, source["path"]), max_bytes=MAX_FILE)

    def pinned_state(self, commit):
        require(isinstance(commit, str) and SHA.fullmatch(commit), "INVALID_COMMIT")
        head = self.head()
        if commit != head:
            comparison = self.api_json(f"repos/{self.repository}/compare/{commit}...{head}")
            require(comparison["status"] in ("ahead", "identical"), "STATE_REF_SCOPE")
        return commit

    def receipt_commit(self, head, path):
        commits = json.loads(self.api(
            f"repos/{self.repository}/commits?sha={head}&path={quote(path, safe='/')}&per_page=2"
        ))
        require(len(commits) == 1, "PUBLICATION_UNCERTAIN")
        return commits[0]["sha"]

    def publication_parent(self, commit):
        metadata = self.api_json(f"repos/{self.repository}/git/commits/{commit}")
        parents = metadata["parents"]
        require(metadata["sha"] == commit and len(parents) == 1
                and SHA.fullmatch(parents[0]["sha"]), "PUBLICATION_UNCERTAIN")
        return parents[0]["sha"]

    def publish(self, head, changed, title, *, rebuild=False, remove=()):
        paths = set(self.paths(head, "progress/")) if rebuild else set()
        generated = {path for path in changed if path.startswith(("progress/indexes/", "progress/state/"))}
        # Immutable old pages remain readable by their historical commit.
        derived_paths = ("progress/indexes/", "progress/state/", "progress/state-roots/", "progress/review-days/")
        deletions = (sorted(path for path in paths - changed.keys() if path.startswith(derived_paths))
                     if rebuild else sorted(remove))
        require(all(path.startswith(derived_paths) for path in deletions), "STATE_DELETE_SCOPE")
        additions = {
            path: body
            for path, body in changed.items()
            if path not in generated or path not in paths
        }
        require(all(path.startswith("progress/") for path in additions), "STATE_WRITE_SCOPE")
        return self._publish(STATE_BRANCH, head, additions, deletions, title)

    def _publish(self, branch, head, additions, deletions, title):
        current_repo = self.api_json(f"repos/{self.repository}")
        require(current_repo["id"] == self.metadata["id"] and current_repo["private"] is True
                and current_repo["fork"] is False, "PRIVATE_INSTALLATION_REQUIRED")
        ref = self.ref(branch)
        require(ref["object"]["sha"] == head, "STALE_HEAD")
        query = "mutation($input:CreateCommitOnBranchInput!){createCommitOnBranch(input:$input){commit{oid}}}"
        changes = {
            "additions": [{"path": path, "contents": base64.b64encode(body).decode()}
                          for path, body in sorted(additions.items())],
            "deletions": [{"path": path} for path in sorted(deletions)],
        }
        inputs = {"branch": {"id": ref["node_id"]}, "expectedHeadOid": head,
                  "message": {"headline": title}, "fileChanges": changes}
        response = self.api_json("graphql", "--input", "-", data={"query": query, "variables": {"input": inputs}})
        commit = response["data"]["createCommitOnBranch"]["commit"]["oid"]
        require(SHA.fullmatch(commit), "PUBLICATION_UNCERTAIN")
        return commit

    def sync(self, operation, payload, installation_id):
        return sync(self, CONTENT_BRANCH, operation, payload, installation_id)

    def issue_comments(self, issue_number):
        route = f"repos/{self.repository}/issues/{issue_number}/comments?per_page=100"
        rows = json.loads(self.api(route))
        require(isinstance(rows, list) and len(rows) < 100, "ISSUE_HISTORY_LIMIT")
        return rows

    def post_result(self, issue_number, result):
        return self.api_json(f"repos/{self.repository}/issues/{issue_number}/comments", "--input", "-",
                             data={"body": canonical(result).decode()})


def branch_request(store, event, actor, ref, sha):
    """Only a freshly created owner request branch at the current trusted runtime."""
    owner = store.metadata["owner"]
    match = BRANCH_REQUEST.fullmatch(ref)
    require(match is not None and event.get("created") is True and event.get("deleted") is False
            and event.get("ref") == ref and SHA.fullmatch(sha)
            and event.get("after") == sha and owner["login"] == actor == event["sender"]["login"]
            and owner["id"] == event["sender"]["id"], "OWNER_BRANCH_REQUIRED")
    require(store.ref(store.metadata["default_branch"])["object"]["sha"] == sha,
            "TRUSTED_WORKFLOW_REF_REQUIRED")
    number = int(match[1])
    issue = store.api_json(f"repos/{store.repository}/issues/{number}")
    require(issue["number"] == number and "pull_request" not in issue, "OWNER_ISSUE_REQUIRED")
    request = issue_request({"issue": issue, "action": "opened", "sender": owner}, actor, owner)
    require(digest(request) == match[2], "REQUEST_BINDING_CONFLICT")
    return number, request


def retry_request(event, actor, owner):
    issue, comment = event["issue"], event["comment"]
    require(event["action"] == "created" and issue["title"] == REQUEST_TITLE
            and owner["login"] == actor == event["sender"]["login"] == comment["user"]["login"]
            and owner["id"] == event["sender"]["id"] == comment["user"]["id"]
            and comment["author_association"] == "OWNER", "OWNER_RETRY_REQUIRED")
    request = issue_request({"issue": issue, "action": "opened", "sender": owner}, actor, owner)
    require(retry_digest(comment["body"]) == request.get("approved_digest"), "RETRY_DIGEST_MISMATCH")
    return request


def issue_request(event, actor, owner):
    issue = event["issue"]
    require(event["action"] == "opened" and issue["title"] == REQUEST_TITLE
            and owner["login"] == actor == event["sender"]["login"] == issue["user"]["login"]
            and owner["id"] == event["sender"]["id"] == issue["user"]["id"]
            and issue["author_association"] == "OWNER", "OWNER_ISSUE_REQUIRED")
    return parse_object(issue["body"].encode(), max_bytes=MAX_ISSUE)


def retry_conflict(operation):
    for _ in range(2):
        try:
            return operation()
        except ValueError as exc:
            if str(exc) != "STALE_HEAD":
                raise
    return operation()


def run_maintenance(store, installation_id, now):
    started = monotonic()
    count = 0
    while True:
        result = retry_conflict(lambda: maintain(store, installation_id, now))
        count += result.get("count", 0)
        if not result.get("has_more"):
            return {**result, "count": count}
        if monotonic() - started >= 8 * 60:
            return {**result, "status": "PENDING_MAINTENANCE", "count": count}


def main():
    issue_number = None
    result = {}
    store = None
    request = None
    started = monotonic()
    try:
        store = GitHub(os.environ["GITHUB_REPOSITORY"], int(os.environ["GITHUB_REPOSITORY_ID"]))
        require(store.metadata["owner"]["type"] == "User", "INDEPENDENT_OWNER_REQUIRED")
        name = os.environ["GITHUB_EVENT_NAME"]
        if name != "push":
            require(os.environ["GITHUB_REF"] == f'refs/heads/{store.metadata["default_branch"]}',
                    "TRUSTED_WORKFLOW_REF_REQUIRED")
        event = parse_object(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes(), max_bytes=512 * 1024)
        require(event["repository"]["id"] == store.metadata["id"] and event["repository"]["private"] is True,
                "PRIVATE_INSTALLATION_REQUIRED")
        installation_id = os.environ["IELTS_FILE_INSTALLATION_ID"]
        now = datetime.now(UTC)
        if name in ("issues", "issue_comment", "push"):
            if name == "push":
                number, request = branch_request(store, event, os.environ["GITHUB_ACTOR"],
                                                 os.environ["GITHUB_REF"], os.environ["GITHUB_SHA"])
            else:
                parser = issue_request if name == "issues" else retry_request
                request = parser(event, os.environ["GITHUB_ACTOR"], store.metadata["owner"])
                number = int(event["issue"]["number"])
            operation, _ = authorize(request, installation_id)
            cached = prior_terminal(store.issue_comments(number), request)
            if cached is not None:
                print(canonical({"transport_status": "TERMINAL_REPLAY_SKIPPED",
                                 "issue_number": number,
                                 "status": cached["status"]}).decode())
                return 0
            # No retry of a synchronization write with uncertain publication.
            # A save uses its original immutable receipt identity instead.
            require(name == "issues" or operation in RECOVERABLE, "RECOVERY_OPERATION_DENIED")
            issue_number = number
            store.post_result(issue_number, {"status": "RUNNING",
                "request_digest": digest(request), "run_id": os.environ.get("GITHUB_RUN_ID"),
                "issue_number": issue_number})
            result = retry_conflict(lambda: process(store, request, installation_id, now))
        elif name == "schedule":
            result = run_maintenance(store, installation_id, now)
        else:
            raise ValueError("UNSUPPORTED_EVENT")
    except SaveShapeError as exc:
        result = {"status": "NOT_SAVED", "code": str(exc), "diagnostics": exc.diagnostics}
    except (ValueError, TypeError, KeyError, IndexError) as exc:
        code = str(exc)
        if re.fullmatch(r"[A-Z][A-Z_]{2,75}", code) is None:
            code = "INVALID_REQUEST_OR_STATE"
        result = {"status": "PENDING" if code.endswith("UNCERTAIN") else "NOT_SAVED", "code": code}
    if issue_number is not None:
        try:
            result = {**result, "request_digest": digest(request), "issue_number": issue_number,
                      "run_id": os.environ.get("GITHUB_RUN_ID"),
                      "transport_status": transport_status(result),
                      "worker_elapsed_seconds": round(monotonic() - started, 3)}
            store.post_result(issue_number, result)
        except ValueError:
            # A lost comment cannot erase a previously committed receipt.
            print('{"status":"PENDING","code":"ISSUE_RESULT_UNAVAILABLE"}')
            return 1
    print(canonical({key: value for key, value in result.items() if key in ("status", "commit", "code", "count", "as_of", "transport_status", "worker_elapsed_seconds", "issue_number", "run_id")}).decode())
    if store is not None:
        print(canonical({"worker_metrics": store.metrics}).decode())
    return int(result["status"] in ("PENDING", "NOT_SAVED"))


if __name__ == "__main__":
    sys.exit(main())
