"""Fork-aware GitHub Issue worker. The trusted default branch supplies all executable code."""

import base64
import json
import os
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from urllib.parse import quote

from file_learning.install import authorize_initialize, commit_env, git, initialize_fork, write_tree
from file_learning.records import STATE_DOCUMENTS, SaveShapeError, canonical, digest, parse_object, validate_path
from file_learning.storage import (
    MANIFEST,
    MAX_FILE,
    MAX_ISSUE,
    authorize,
    fields,
    maintain,
    process,
    record,
    require,
)
from file_learning.sync import LEGACY_UPSTREAM, sync
from file_learning.transport import BRANCH_REQUEST, RECOVERABLE, prior_terminal, retry_digest, transport_status

REQUEST_TITLE = "IELTS learning request"
STATE_BRANCH = "learning-state"
CONTENT_BRANCH = "learning-content"
READ_ONLY_OPERATIONS = frozenset({"due", "errors", "report", "sync_preview"})
SHA = re.compile(r"[a-f0-9]{40}")
REPO = re.compile(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+")
TEMPLATE_CONFIG_PATH = Path(__file__).with_name("template.json")


def load_template_config(path=None):
    target = Path(path) if path is not None else TEMPLATE_CONFIG_PATH
    cfg = parse_object(target.read_bytes(), max_bytes=16 * 1024)
    mode = cfg.get("mode", "public_fork")
    require(mode in ("public_fork", "private"), "INVALID_TEMPLATE_CONFIG")
    template_repo = cfg.get("template_repository")
    require(isinstance(template_repo, str) and REPO.fullmatch(template_repo) is not None,
            "INVALID_TEMPLATE_CONFIG")
    template_id = cfg.get("template_repository_id")
    require(template_id is None or (type(template_id) is int and template_id > 0),
            "INVALID_TEMPLATE_CONFIG")
    return {
        "mode": mode,
        "template_repository": template_repo,
        "template_repository_id": template_id,
        "default_timezone": cfg.get("default_timezone", "UTC"),
        "default_band_target": cfg.get("default_band_target", 7.5),
        "default_maintenance_authorized": cfg.get("default_maintenance_authorized", True),
    }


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


def validate_repository_metadata(repo_meta, expected_repository, expected_repository_id,
                                 *, mode="public_fork", template_config=None):
    """Verify repository identity, visibility, fork parent, and template write prohibition."""
    require(isinstance(repo_meta, dict), "INVALID_REPOSITORY")
    require(repo_meta.get("id") == expected_repository_id, "REPOSITORY_ID_MISMATCH")
    require(repo_meta.get("full_name", "").lower() == expected_repository.lower(), "INVALID_REPOSITORY")
    owner = repo_meta.get("owner")
    require(
        isinstance(owner, dict)
        and owner.get("type") == "User"
        and isinstance(owner.get("login"), str)
        and type(owner.get("id")) is int,
        "INDEPENDENT_OWNER_REQUIRED",
    )
    if mode == "private":
        require(repo_meta.get("private") is True and repo_meta.get("fork") is False,
                "PRIVATE_INSTALLATION_REQUIRED")
        return repo_meta
    require(mode == "public_fork", "INVALID_TEMPLATE_CONFIG")
    cfg = template_config or load_template_config()
    template_id = cfg["template_repository_id"]
    template_repo = cfg["template_repository"]
    require(type(template_id) is int and template_id > 0, "TEMPLATE_IDENTITY_UNCONFIGURED")
    require(
        repo_meta.get("id") != template_id
        and repo_meta.get("full_name", "").lower() != template_repo.lower()
        and repo_meta.get("is_template") is not True,
        "TEMPLATE_WRITE_DENIED",
    )
    require(repo_meta.get("private") is False, "PUBLIC_FORK_REQUIRED")
    if repo_meta.get("fork") is True:
        parent = repo_meta.get("parent")
        require(
            isinstance(parent, dict)
            and parent.get("id") == template_id
            and parent.get("full_name", "").lower() == template_repo.lower()
            and parent.get("private") is False,
            "APPROVED_TEMPLATE_PARENT_REQUIRED",
        )
    else:
        tpl_ref = repo_meta.get("template_repository")
        require(
            isinstance(tpl_ref, dict)
            and tpl_ref.get("id") == template_id
            and tpl_ref.get("full_name", "").lower() == template_repo.lower()
            and tpl_ref.get("private") is False,
            "PUBLIC_FORK_REQUIRED",
        )
    return repo_meta


class GitHub:
    def __init__(self, repository, repository_id, *, mode=None, template_config=None):
        require(REPO.fullmatch(repository), "INVALID_REPOSITORY")
        self.repository = repository
        self.repository_id = repository_id
        self.template_config = template_config if template_config is not None else load_template_config()
        self.mode = mode if mode is not None else self.template_config["mode"]
        self.metrics = {"github_calls": 0, "git_fetches": 0}
        self.known = set()
        self.sources = set()
        self._batch = None
        self.metadata = self._verify_repository(self.api_json(f"repos/{repository}"))

    def _verify_repository(self, repo_meta):
        return validate_repository_metadata(
            repo_meta,
            self.repository,
            self.repository_id,
            mode=self.mode,
            template_config=self.template_config,
        )

    def api(self, path, *args, data=None, optional=False):
        self.metrics["github_calls"] += 1
        result = command(["gh", "api", path, *args], canonical(data) if data is not None else None)
        if result.returncode:
            if optional and b"(HTTP 404)" in result.stderr:
                return None
            if path == "graphql" and provider_stale(result.stdout):
                raise ValueError("STALE_HEAD")
            # Distinguish GET failures while retaining uncertainty: a read
            # may follow a successful publication. Never reclassify an
            # uncertain mutation as a definitive failure.
            if data is None and not args and path != "graphql":
                status = re.search(rb"\(HTTP (401|403|404|422)\)", result.stderr)
                if status:
                    code = {b"401": "GITHUB_READ_UNAUTHORIZED_UNCERTAIN",
                            b"403": "GITHUB_READ_FORBIDDEN_UNCERTAIN",
                            b"404": "GITHUB_READ_NOT_FOUND_UNCERTAIN",
                            b"422": "GITHUB_READ_UNPROCESSABLE_UNCERTAIN"}[status.group(1)]
                    raise ValueError(code)
            raise ValueError("GITHUB_UNCERTAIN")
        return result.stdout

    def api_json(self, path, *args, data=None, optional=False):
        raw = self.api(path, *args, data=data, optional=optional)
        if raw is None:
            return None
        return parse_object(raw, max_bytes=16 * 1024 * 1024)

    def ref(self, branch, *, optional=False):
        return self.api_json(f"repos/{self.repository}/git/ref/heads/{branch}", optional=optional)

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

    def verify_template_commit(self, commit):
        require(isinstance(commit, str) and SHA.fullmatch(commit), "INVALID_SOURCE_COMMIT")
        template_repo = self.template_config["template_repository"]
        template_id = self.template_config["template_repository_id"]
        template_meta = self.api_json(f"repos/{template_repo}")
        require(
            template_meta.get("id") == template_id
            and template_meta.get("full_name", "").lower() == template_repo.lower()
            and template_meta.get("private") is False,
            "APPROVED_TEMPLATE_PARENT_REQUIRED",
        )
        try:
            found = self.api_json(f"repos/{template_repo}/commits/{commit}", optional=True)
        except ValueError as exc:
            if str(exc) == "GITHUB_READ_UNPROCESSABLE_UNCERTAIN":
                raise ValueError("TEMPLATE_SOURCE_COMMIT_INVALID") from None
            raise
        require(found is not None and found.get("sha") == commit, "TEMPLATE_SOURCE_COMMIT_INVALID")
        tree_sha = found.get("commit", {}).get("tree", {}).get("sha")
        require(isinstance(tree_sha, str) and SHA.fullmatch(tree_sha), "TEMPLATE_SOURCE_COMMIT_INVALID")
        return tree_sha

    def commit_tree(self, commit):
        require(isinstance(commit, str) and SHA.fullmatch(commit), "INVALID_COMMIT")
        found = self.api_json(f"repos/{self.repository}/git/commits/{commit}")
        tree_sha = found.get("tree", {}).get("sha")
        require(isinstance(tree_sha, str) and SHA.fullmatch(tree_sha), "INVALID_COMMIT")
        return tree_sha

    def create_initial_branches(self, source_commit, content_extra, state_files,
                                *, create_content=True, create_state=True):
        """Atomically push new learning-content and/or learning-state branches into this fork only."""
        self._verify_repository(self.api_json(f"repos/{self.repository}"))
        if create_content:
            self._fetch(source_commit)
        cenv = commit_env()
        created = {}
        refspecs = []
        leases = []
        with TemporaryDirectory(prefix="ielts-fork-init-") as temp:
            root = Path(temp)
            if create_content:
                tree = write_tree(root / "content", content_extra, parent=source_commit, remove_workflows=True)
                content_sha = git(
                    "commit-tree", tree, "-p", source_commit,
                    "-m", "Initialize fork learning materials", env=cenv,
                )
                created[CONTENT_BRANCH] = content_sha
                refspecs.append(f"{content_sha}:refs/heads/{CONTENT_BRANCH}")
                leases.append(f"--force-with-lease=refs/heads/{CONTENT_BRANCH}:")
            if create_state:
                tree = write_tree(root / "state", state_files)
                state_sha = git(
                    "commit-tree", tree,
                    "-m", "Initialize empty fork learner-state", env=cenv,
                )
                created[STATE_BRANCH] = state_sha
                refspecs.append(f"{state_sha}:refs/heads/{STATE_BRANCH}")
                leases.append(f"--force-with-lease=refs/heads/{STATE_BRANCH}:")
        push_args = [
            "git", "-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential",
            "push", "--atomic", *leases, f"https://github.com/{self.repository}.git", *refspecs,
        ]
        result = command(push_args)
        if result.returncode:
            stderr = result.stderr.decode("utf-8", errors="replace").lower()
            if any(token in stderr for token in ("stale info", "already exists", "rejected", "fetch first")):
                raise ValueError("BRANCH_EXISTS_RACE")
            raise ValueError("GITHUB_UNCERTAIN")
        for sha in created.values():
            self.known.add(sha)
        self._close_batch()
        return created

    def verify_source(self, source):
        repository, commit, path = (source[key] for key in ("repository", "commit", "path"))
        require(repository == self.repository and SHA.fullmatch(commit), "SOURCE_REPO_SCOPE")
        validate_path(path)
        require(path.startswith(("knowledge/", "library/private/", "curriculum/", "principles/",
                                 "agent-runtime/", "rules/")), "SOURCE_PATH_SCOPE")
        binding = (path, commit)
        if binding not in self.sources:
            # Use the fork's own copy of the immutable source. Saves perform no upstream check.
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
        self._verify_repository(self.api_json(f"repos/{self.repository}"))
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
        if self.mode == "public_fork":
            return sync(
                self, CONTENT_BRANCH, operation, payload, installation_id,
                upstream=self.template_config["template_repository"],
                template_repository_id=self.template_config["template_repository_id"],
            )
        return sync(self, CONTENT_BRANCH, operation, payload, installation_id, upstream=LEGACY_UPSTREAM)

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
            and "pull_request" not in issue
            and owner["login"] == actor == event["sender"]["login"] == comment["user"]["login"]
            and owner["id"] == event["sender"]["id"] == comment["user"]["id"]
            and comment["author_association"] == "OWNER", "OWNER_RETRY_REQUIRED")
    request = issue_request({"issue": issue, "action": "opened", "sender": owner}, actor, owner)
    require(retry_digest(comment["body"]) == request.get("approved_digest"), "RETRY_DIGEST_MISMATCH")
    return request


def issue_request(event, actor, owner):
    issue = event["issue"]
    require(event["action"] == "opened" and issue["title"] == REQUEST_TITLE
            and "pull_request" not in issue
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


def resolve_installation_id(store):
    """Resolve the authoritative installation_id dynamically for public forks or from env in private mode."""
    if store.mode == "private":
        installation_id = os.environ.get("IELTS_FILE_INSTALLATION_ID")
        require(bool(installation_id), "INSTALLATION_ID_MISSING")
        return installation_id
    state_ref = store.ref(STATE_BRANCH, optional=True)
    if state_ref is None:
        return None
    manifest = record(store, state_ref["object"]["sha"], MANIFEST)
    require(STATE_DOCUMENTS["manifest"].is_valid(manifest), "INVALID_INSTALLATION_STATE")
    return manifest["installation_id"]


def verify_event_repository(event, store):
    event_repo = event.get("repository")
    require(isinstance(event_repo, dict) and event_repo.get("id") == store.metadata["id"],
            "REPOSITORY_ID_MISMATCH")
    if store.mode == "private":
        require(event_repo.get("private") is True and event_repo.get("fork") is False,
                "PRIVATE_INSTALLATION_REQUIRED")
    else:
        template_id = store.template_config["template_repository_id"]
        require(event_repo.get("id") != template_id and event_repo.get("is_template") is not True,
                "TEMPLATE_WRITE_DENIED")
        require(event_repo.get("private") is False and event_repo.get("fork") == store.metadata["fork"],
                "PUBLIC_FORK_REQUIRED")


def execute_worker_event(store, event, *, event_name, actor, ref, sha, run_id=None, now=None):
    """Execute one GitHub Actions event against a verified store. Used by main() and tests."""
    now = now or datetime.now(UTC)
    issue_number = None
    request = None
    result = {}
    started = monotonic()
    try:
        require(store.metadata["owner"]["type"] == "User", "INDEPENDENT_OWNER_REQUIRED")
        if event_name != "push":
            require(ref == f'refs/heads/{store.metadata["default_branch"]}',
                    "TRUSTED_WORKFLOW_REF_REQUIRED")
        verify_event_repository(event, store)
        if event_name in ("issues", "issue_comment", "push"):
            if event_name == "push":
                number, request = branch_request(store, event, actor, ref, sha)
            else:
                parser = issue_request if event_name == "issues" else retry_request
                request = parser(event, actor, store.metadata["owner"])
                number = int(event["issue"]["number"])
            if request.get("operation") == "initialize":
                operation, payload = authorize_initialize(request, store)
                cached = prior_terminal(store.issue_comments(number), request)
                if cached is not None:
                    return 0, {"transport_status": "TERMINAL_REPLAY_SKIPPED",
                               "issue_number": number, "status": cached["status"]}
                require(event_name == "issues" or operation in RECOVERABLE, "RECOVERY_OPERATION_DENIED")
                issue_number = number
                store.post_result(issue_number, {
                    "status": "RUNNING", "request_digest": digest(request),
                    "run_id": run_id, "issue_number": issue_number,
                })
                result = initialize_fork(store, payload)
            else:
                installation_id = resolve_installation_id(store)
                if installation_id is None:
                    fields(request, "operation payload approved_digest")
                    require(request["approved_digest"] == digest(request["payload"]), "APPROVAL_MISMATCH")
                    operation = request["operation"]
                    if operation in READ_ONLY_OPERATIONS:
                        cached = prior_terminal(store.issue_comments(number), request)
                        if cached is not None:
                            return 0, {"transport_status": "TERMINAL_REPLAY_SKIPPED",
                                       "issue_number": number, "status": cached["status"]}
                        issue_number = number
                        result = {"status": "NOT_INITIALIZED", "code": "FORK_NOT_INITIALIZED"}
                    else:
                        raise ValueError("FORK_NOT_INITIALIZED")
                else:
                    operation, _ = authorize(request, installation_id)
                    cached = prior_terminal(store.issue_comments(number), request)
                    if cached is not None:
                        return 0, {"transport_status": "TERMINAL_REPLAY_SKIPPED",
                                   "issue_number": number, "status": cached["status"]}
                    # No retry of a synchronization write with uncertain publication.
                    # A save uses its original immutable receipt identity instead.
                    require(event_name == "issues" or operation in RECOVERABLE, "RECOVERY_OPERATION_DENIED")
                    issue_number = number
                    store.post_result(issue_number, {
                        "status": "RUNNING", "request_digest": digest(request),
                        "run_id": run_id, "issue_number": issue_number,
                    })
                    result = retry_conflict(lambda: process(store, request, installation_id, now))
        elif event_name == "schedule":
            installation_id = resolve_installation_id(store)
            if installation_id is None:
                result = {"status": "NOT_INITIALIZED", "code": "FORK_NOT_INITIALIZED"}
            else:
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
            result = {
                **result,
                "request_digest": digest(request),
                "issue_number": issue_number,
                "run_id": run_id,
                "transport_status": transport_status(result),
                "worker_elapsed_seconds": round(monotonic() - started, 3),
            }
            store.post_result(issue_number, result)
        except ValueError:
            return 1, {"status": "PENDING", "code": "ISSUE_RESULT_UNAVAILABLE"}
    return int(result["status"] in ("PENDING", "NOT_SAVED")), result


def main():
    store = None
    try:
        mode = os.environ.get("IELTS_FILE_EXECUTION_MODE") or None
        store = GitHub(os.environ["GITHUB_REPOSITORY"], int(os.environ["GITHUB_REPOSITORY_ID"]), mode=mode)
        event = parse_object(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes(), max_bytes=512 * 1024)
        exit_code, result = execute_worker_event(
            store,
            event,
            event_name=os.environ["GITHUB_EVENT_NAME"],
            actor=os.environ.get("GITHUB_ACTOR", ""),
            ref=os.environ.get("GITHUB_REF", ""),
            sha=os.environ.get("GITHUB_SHA", ""),
            run_id=os.environ.get("GITHUB_RUN_ID"),
        )
    except (ValueError, TypeError, KeyError, IndexError) as exc:
        code = str(exc)
        if re.fullmatch(r"[A-Z][A-Z_]{2,75}", code) is None:
            code = "INVALID_REQUEST_OR_STATE"
        result = {"status": "PENDING" if code.endswith("UNCERTAIN") else "NOT_SAVED", "code": code}
        exit_code = 1
    summary_keys = (
        "status", "commit", "code", "count", "as_of", "transport_status",
        "worker_elapsed_seconds", "issue_number", "run_id",
        "installation_id", "content_commit", "state_commit", "revision", "sequence",
    )
    print(canonical({key: value for key, value in result.items() if key in summary_keys}).decode())
    if store is not None:
        print(canonical({"worker_metrics": store.metrics}).decode())
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
