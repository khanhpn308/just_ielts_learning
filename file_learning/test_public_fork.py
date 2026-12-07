"""Comprehensive unit, security, isolation, initialization, and release tests for Public Template + Per-User Forks."""

import json
import subprocess
import unittest
from unittest.mock import patch
from copy import deepcopy
from datetime import UTC, datetime
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from file_learning.github_worker import (
    CONTENT_BRANCH,
    GitHub,
    REQUEST_TITLE,
    STATE_BRANCH,
    execute_worker_event,
    load_template_config,
    validate_repository_metadata,
)
from file_learning.install import authorize_initialize, commit_env, initialize_fork, write_tree
from file_learning.records import canonical, digest
from file_learning.release_template import assemble_template, audit_tree
from file_learning.routing import ROOT, plan
from file_learning.storage import ACTIVE, CHECKPOINT, MANIFEST, PROFILE, init_files, record
from file_learning.sync import SOURCE, sync
from file_learning.test_storage import NOW, OPENED, SAVE, SESSION, learning_rows
from file_learning.transport import BOT_ID, transport_status

TEMPLATE_REPO = "khanhpn308/just-ielts-template"
TEMPLATE_ID = 900000001
TEMPLATE_SHA = "a" * 40
TEMPLATE_SHA_V2 = "b" * 40


def make_template_cfg(template_id=TEMPLATE_ID, repo=TEMPLATE_REPO):
    return {
        "mode": "public_fork",
        "template_repository": repo,
        "template_repository_id": template_id,
        "default_timezone": "UTC",
        "default_band_target": 7.5,
        "default_maintenance_authorized": True,
    }


def make_repo_meta(repo, repo_id, *, owner_login, owner_id, owner_type="User",
                   private=False, fork=True, parent_id=TEMPLATE_ID, parent_repo=TEMPLATE_REPO,
                   parent_private=False):
    meta = {
        "id": repo_id,
        "full_name": repo,
        "private": private,
        "fork": fork,
        "default_branch": "main",
        "owner": {"login": owner_login, "id": owner_id, "type": owner_type},
    }
    if fork and parent_id is not None:
        meta["parent"] = {"id": parent_id, "full_name": parent_repo, "private": parent_private}
    return meta


def make_request(operation, payload):
    return {"operation": operation, "payload": payload, "approved_digest": digest(payload)}


def make_init_request(repo_id, *, template_id=TEMPLATE_ID, source_commit=TEMPLATE_SHA,
                      request_id="00000000-0000-4000-8000-000000000701",
                      timezone="Asia/Bangkok", band_target=7.5, maintenance_authorized=True):
    return make_request("initialize", {
        "repository_id": repo_id,
        "template_repository_id": template_id,
        "source_commit": source_commit,
        "request_id": request_id,
        "timezone": timezone,
        "band_target": band_target,
        "maintenance_authorized": maintenance_authorized,
    })


def make_issue_event(repo_meta, body_obj, *, actor_login=None, actor_id=None,
                     author_association="OWNER", action="opened", issue_number=1,
                     title=REQUEST_TITLE, is_pr=False):
    owner = repo_meta["owner"]
    user = {"login": actor_login or owner["login"], "id": actor_id if actor_id is not None else owner["id"]}
    issue = {
        "number": issue_number,
        "title": title,
        "user": user,
        "author_association": author_association,
        "body": canonical(body_obj).decode(),
    }
    if is_pr:
        issue["pull_request"] = {"url": "https://example.invalid/pr/1"}
    return {
        "action": action,
        "sender": user,
        "repository": {
            "id": repo_meta["id"],
            "full_name": repo_meta["full_name"],
            "private": repo_meta["private"],
            "fork": repo_meta["fork"],
        },
        "issue": issue,
    }


def make_retry_event(repo_meta, body_obj, *, retry_digest_val, commenter_login=None, commenter_id=None,
                     commenter_assoc="OWNER", issue_owner_login=None, issue_owner_id=None, issue_number=1):
    owner = repo_meta["owner"]
    issue_user = {"login": issue_owner_login or owner["login"],
                  "id": issue_owner_id if issue_owner_id is not None else owner["id"]}
    comment_user = {"login": commenter_login or owner["login"],
                    "id": commenter_id if commenter_id is not None else owner["id"]}
    return {
        "action": "created",
        "sender": comment_user,
        "repository": {
            "id": repo_meta["id"],
            "full_name": repo_meta["full_name"],
            "private": repo_meta["private"],
            "fork": repo_meta["fork"],
        },
        "issue": {
            "number": issue_number,
            "title": REQUEST_TITLE,
            "user": issue_user,
            "author_association": "OWNER",
            "body": canonical(body_obj).decode(),
        },
        "comment": {
            "user": comment_user,
            "author_association": commenter_assoc,
            "body": canonical({"operation": "retry", "approved_digest": retry_digest_val}).decode(),
        },
    }


class ForkMemoryStore:
    """In-memory multi-branch fork store with template provenance and race injection."""

    def __init__(self, repo_meta, *, template_cfg=None, template_commits=None, mode="public_fork"):
        self.repository = repo_meta["full_name"]
        self.repository_id = repo_meta["id"]
        self.mode = mode
        self.template_config = template_cfg or make_template_cfg()
        self.metadata = validate_repository_metadata(
            repo_meta, self.repository, self.repository_id,
            mode=self.mode, template_config=self.template_config,
        )
        self.template_commits = template_commits if template_commits is not None else {
            TEMPLATE_SHA: {"knowledge/vocabulary/topics/education_and_learning.json": b'{"module":"vocabulary","topic_id":"education_and_learning","items":[]}'},
        }
        self.branches = {"main": TEMPLATE_SHA}
        self.snapshots = {TEMPLATE_SHA: dict(self.template_commits.get(TEMPLATE_SHA, {}))}
        self.parents = {}
        self.receipts = {}
        self.receipt_edits = set()
        self.comments = {}
        self.before_init_push = None
        self.before_publish = None
        self.metrics = {"github_calls": 0, "git_fetches": 0}
        self.upstream_meta = {
            "id": self.template_config["template_repository_id"],
            "full_name": self.template_config["template_repository"],
            "private": False,
        }
        self.upstream_main = TEMPLATE_SHA

    def ref(self, branch, *, optional=False):
        if branch not in self.branches:
            if optional:
                return None
            raise ValueError("GITHUB_UNCERTAIN")
        return {"object": {"sha": self.branches[branch]}, "node_id": f"node:{branch}"}

    def head(self):
        return self.ref(STATE_BRANCH)["object"]["sha"]

    def paths(self, head, prefix):
        return sorted(path for path in self.snapshots[head] if path.startswith(prefix))

    def read(self, head, path, *, optional=False):
        snap = self.snapshots[head]
        if path not in snap:
            if optional:
                return None
            raise ValueError("PINNED_FILE_UNAVAILABLE")
        return snap[path]

    def read_at_path(self, path, head):
        return self.read(head, path)

    def verify_template_commit(self, commit):
        if commit not in self.template_commits:
            raise ValueError("TEMPLATE_SOURCE_COMMIT_INVALID")
        return sha1(canonical([[k, v.hex()] for k, v in sorted(self.template_commits[commit].items())])).hexdigest()

    def commit_tree(self, commit):
        return sha1(canonical([[k, v.hex()] for k, v in sorted(self.snapshots[commit].items())])).hexdigest()

    def create_initial_branches(self, source_commit, content_extra, state_files,
                                *, create_content=True, create_state=True):
        if self.before_init_push is not None:
            cb, self.before_init_push = self.before_init_push, None
            cb()
        if (create_content and CONTENT_BRANCH in self.branches) or (create_state and STATE_BRANCH in self.branches):
            raise ValueError("BRANCH_EXISTS_RACE")
        created = {}
        if create_content:
            snap = dict(self.snapshots[source_commit])
            snap.update(content_extra)
            sha = sha1(canonical(["content", source_commit, sorted(content_extra)])).hexdigest()
            self.snapshots[sha] = snap
            self.parents[sha] = source_commit
            self.branches[CONTENT_BRANCH] = sha
            created[CONTENT_BRANCH] = sha
        if create_state:
            sha = sha1(canonical(["state", sorted(state_files), state_files[MANIFEST].decode()])).hexdigest()
            self.snapshots[sha] = dict(state_files)
            self.branches[STATE_BRANCH] = sha
            created[STATE_BRANCH] = sha
        return created

    def verify_source(self, source):
        if source["repository"] != self.repository:
            raise ValueError("SOURCE_REPO_SCOPE")
        if not source["path"].startswith(("knowledge/", "rules/", "curriculum/", "principles/", "agent-runtime/")):
            raise ValueError("SOURCE_PATH_SCOPE")

    def publish(self, head, changes, title, *, rebuild=False, remove=()):
        return self._publish(STATE_BRANCH, head, changes, remove, title)

    def _publish(self, branch, head, additions, deletions, title):
        if self.before_publish is not None:
            cb, self.before_publish = self.before_publish, None
            cb()
        if self.branches.get(branch) != head:
            raise ValueError("STALE_HEAD")
        new_head = sha1(canonical([branch, head, sorted(additions), sorted(deletions), title])).hexdigest()
        self.parents[new_head] = head
        self.snapshots[new_head] = {
            p: raw for p, raw in self.snapshots[head].items() if p not in set(deletions)
        } | additions
        for path in additions:
            if path.startswith("progress/receipts/"):
                if path in self.receipts:
                    self.receipt_edits.add(path)
                self.receipts[path] = new_head
        self.branches[branch] = new_head
        return new_head

    def receipt_commit(self, head, path):
        if path in self.receipt_edits:
            raise ValueError("PUBLICATION_UNCERTAIN")
        return self.receipts[path]

    def publication_parent(self, commit):
        return self.parents[commit]

    def issue_comments(self, issue_number):
        return list(self.comments.get(issue_number, []))

    def post_result(self, issue_number, result):
        entry = {
            "user": {"id": BOT_ID, "login": "github-actions[bot]", "type": "Bot"},
            "performed_via_github_app": {"slug": "github-actions"},
            "body": canonical(result).decode(),
        }
        self.comments.setdefault(issue_number, []).append(entry)
        return entry

    def api_json(self, path, *args, data=None, optional=False):
        up = self.template_config["template_repository"]
        if path == f"repos/{up}":
            return dict(self.upstream_meta)
        if path == f"repos/{up}/commits/main":
            return {"sha": self.upstream_main}
        if path.startswith(f"repos/{up}/git/trees/"):
            commit = path.split("/")[-1].split("?")[0]
            tree = []
            for rel, body in sorted(self.template_commits[commit].items()):
                blob_sha = sha1(f"blob {len(body)}\0".encode() + body).hexdigest()
                tree.append({"path": rel, "mode": "100644", "type": "blob", "sha": blob_sha, "size": len(body)})
            return {"truncated": False, "tree": tree}
        raise ValueError("GITHUB_UNCERTAIN")

    def api(self, path, *args, data=None, optional=False):
        up = self.template_config["template_repository"]
        if path.startswith(f"repos/{up}/contents/"):
            rest = path[len(f"repos/{up}/contents/"):]
            rel, _, ref = rest.partition("?ref=")
            return self.template_commits[ref][rel]
        raise ValueError("GITHUB_UNCERTAIN")

    def sync(self, operation, payload, installation_id):
        return sync(
            self, CONTENT_BRANCH, operation, payload, installation_id,
            upstream=self.template_config["template_repository"],
            template_repository_id=self.template_config["template_repository_id"],
        )


class PublicForkArchitectureTests(unittest.TestCase):
    def setUp(self):
        self.cfg = make_template_cfg()
        self.fork_a_meta = make_repo_meta("alice/just-ielts-template", 1001, owner_login="alice", owner_id=501)
        self.fork_b_meta = make_repo_meta("bob/just-ielts-template", 1002, owner_login="bob", owner_id=502)

    # --- 1. Repository Identity & Template Write Prohibition ---
    def test_repository_identity_validation_and_template_rejection(self):
        # Approved public direct fork passes
        ok = validate_repository_metadata(self.fork_a_meta, "alice/just-ielts-template", 1001,
                                          mode="public_fork", template_config=self.cfg)
        self.assertEqual(ok["id"], 1001)

        # Canonical template itself is rejected (even by template owner)
        tpl = make_repo_meta(TEMPLATE_REPO, TEMPLATE_ID, owner_login="khanhpn308", owner_id=239589999, fork=False)
        with self.assertRaisesRegex(ValueError, "TEMPLATE_WRITE_DENIED"):
            validate_repository_metadata(tpl, TEMPLATE_REPO, TEMPLATE_ID, mode="public_fork", template_config=self.cfg)

        # Unrelated public non-fork repo rejected
        non_fork = make_repo_meta("alice/other", 1003, owner_login="alice", owner_id=501, fork=False)
        with self.assertRaisesRegex(ValueError, "PUBLIC_FORK_REQUIRED"):
            validate_repository_metadata(non_fork, "alice/other", 1003, mode="public_fork", template_config=self.cfg)

        # Private fork rejected in public_fork mode
        priv_fork = make_repo_meta("alice/just-ielts-template", 1004, owner_login="alice", owner_id=501, private=True)
        with self.assertRaisesRegex(ValueError, "PUBLIC_FORK_REQUIRED"):
            validate_repository_metadata(priv_fork, "alice/just-ielts-template", 1004, mode="public_fork", template_config=self.cfg)

        # Fork of another learner's fork (wrong parent ID) rejected
        fork_of_fork = make_repo_meta("charlie/just-ielts-template", 1005, owner_login="charlie", owner_id=503,
                                      parent_id=1001, parent_repo="alice/just-ielts-template")
        with self.assertRaisesRegex(ValueError, "APPROVED_TEMPLATE_PARENT_REQUIRED"):
            validate_repository_metadata(fork_of_fork, "charlie/just-ielts-template", 1005,
                                         mode="public_fork", template_config=self.cfg)

        # Wrong repository ID rejected
        with self.assertRaisesRegex(ValueError, "REPOSITORY_ID_MISMATCH"):
            validate_repository_metadata(self.fork_a_meta, "alice/just-ielts-template", 9999,
                                         mode="public_fork", template_config=self.cfg)

        # Organization owner rejected
        org_fork = make_repo_meta("org/just-ielts-template", 1006, owner_login="org", owner_id=506,
                                  owner_type="Organization")
        with self.assertRaisesRegex(ValueError, "INDEPENDENT_OWNER_REQUIRED"):
            validate_repository_metadata(org_fork, "org/just-ielts-template", 1006,
                                         mode="public_fork", template_config=self.cfg)

        # Unconfigured template_repository_id fails closed
        with self.assertRaisesRegex(ValueError, "TEMPLATE_IDENTITY_UNCONFIGURED"):
            validate_repository_metadata(self.fork_a_meta, "alice/just-ielts-template", 1001,
                                         mode="public_fork", template_config=make_template_cfg(template_id=None))

        # Approved public template-generated installation (owner self-use path when GitHub forbids self-fork)
        gen_meta = {
            **make_repo_meta("khanhpn308/my-ielts-study", 1007, owner_login="khanhpn308", owner_id=239589999,
                             fork=False, parent_id=None),
            "is_template": False,
            "template_repository": {"id": TEMPLATE_ID, "full_name": TEMPLATE_REPO, "private": False},
        }
        self.assertEqual(
            validate_repository_metadata(gen_meta, "khanhpn308/my-ielts-study", 1007,
                                         mode="public_fork", template_config=self.cfg)["id"],
            1007,
        )
        gen_store = ForkMemoryStore(gen_meta, template_cfg=self.cfg)
        gen_main = "d" * 40
        gen_store.branches["main"] = gen_main
        gen_store.snapshots[gen_main] = dict(gen_store.snapshots[TEMPLATE_SHA])
        gen_init = initialize_fork(gen_store, make_init_request(1007, source_commit=TEMPLATE_SHA)["payload"])
        self.assertEqual(gen_init["status"], "INITIALIZED")
        self.assertEqual(
            json.loads(gen_store.read(gen_init["content_commit"], SOURCE).decode())["commit"],
            TEMPLATE_SHA,
        )

        # Historical private mode preserved
        priv = make_repo_meta("alice/private-ielts", 2001, owner_login="alice", owner_id=501,
                              private=True, fork=False, parent_id=None)
        self.assertEqual(
            validate_repository_metadata(priv, "alice/private-ielts", 2001, mode="private")["id"], 2001
        )
        with self.assertRaisesRegex(ValueError, "PRIVATE_INSTALLATION_REQUIRED"):
            validate_repository_metadata(self.fork_a_meta, "alice/just-ielts-template", 1001, mode="private")

    def test_template_generated_copy_rejects_local_sha_and_preserves_state(self):
        meta = dict(self.fork_a_meta, fork=False, is_template=False,
                    template_repository={"id": TEMPLATE_ID, "full_name": TEMPLATE_REPO, "private": False})
        store = ForkMemoryStore(meta, template_cfg=self.cfg)
        local_sha = "d" * 40
        store.branches["main"] = local_sha
        store.snapshots[local_sha] = dict(store.snapshots[TEMPLATE_SHA])
        wrong = make_init_request(meta["id"], source_commit=local_sha)
        with self.assertRaisesRegex(ValueError, "TEMPLATE_SOURCE_COMMIT_INVALID"):
            initialize_fork(store, wrong["payload"])
        self.assertEqual(store.branches, {"main": local_sha})
        correct = make_init_request(meta["id"], source_commit=TEMPLATE_SHA)
        path = next(iter(store.snapshots[local_sha]))
        store.snapshots[local_sha][path] = b"changed bytes"
        with self.assertRaisesRegex(ValueError, "SOURCE_COMMIT_MISMATCH"):
            initialize_fork(store, correct["payload"])
        self.assertEqual(store.branches, {"main": local_sha})
        store.snapshots[local_sha] = dict(store.snapshots[TEMPLATE_SHA])
        result = initialize_fork(store, correct["payload"])
        self.assertEqual(result["status"], "INITIALIZED")
        self.assertEqual(json.loads(store.read(result["content_commit"], SOURCE))["commit"], TEMPLATE_SHA)

    def test_template_commit_http_422_is_definitive_but_mutations_uncertain(self):
        store = GitHub.__new__(GitHub)
        store.metrics = {"github_calls": 0}
        store.template_config = self.cfg
        response = subprocess.CompletedProcess([], 1, b"", b"gh: No commit found (HTTP 422)")
        with patch("file_learning.github_worker.command", return_value=response):
            with self.assertRaisesRegex(ValueError, "GITHUB_READ_UNPROCESSABLE_UNCERTAIN"):
                store.api("repos/example/template/commits/" + TEMPLATE_SHA)
            with self.assertRaisesRegex(ValueError, "GITHUB_UNCERTAIN"):
                store.api("repos/example/personal/issues", "--input", "-", data={})
        with patch.object(store, "api_json", side_effect=[
            {"id": TEMPLATE_ID, "full_name": TEMPLATE_REPO, "private": False},
            ValueError("GITHUB_READ_UNPROCESSABLE_UNCERTAIN"),
        ]):
            with self.assertRaisesRegex(ValueError, "TEMPLATE_SOURCE_COMMIT_INVALID"):
                store.verify_template_commit(TEMPLATE_SHA)

    def test_project_and_request_contracts_support_both_installation_types(self):
        project = (ROOT / "agent-runtime/PROJECT.md").read_text()
        requests = (ROOT / "agent-runtime/contracts/requests.md").read_text()
        session = (ROOT / "agent-runtime/contracts/session.md").read_text()
        self.assertIn("Personal repository URL: https://github.com/<OWNER>/<PERSONAL_REPO>", project)
        setup = (ROOT / "SETUP.md").read_text()
        self.assertIn("Personal repository URL: https://github.com/<OWNER>/<PERSONAL_REPO>", setup)
        self.assertIn("ChatGPT Project Instructions", setup)
        self.assertIn("template_repository.id", project)
        self.assertIn("source_commit", requests)
        self.assertIn("canonical commit SHA, NOT the personal commit SHA", requests)
        self.assertIn("template_repository.id", session)

    # --- 2. Initialization: fresh, repeated, concurrent, partial, corrupt, read-only before init ---
    def test_first_use_initialization_idempotency_and_read_only_before_init(self):
        store = ForkMemoryStore(self.fork_a_meta, template_cfg=self.cfg)

        # Read-only query before initialization returns NOT_INITIALIZED and creates NO branches
        ro_req = make_request("due", {
            "installation_id": None, "as_of": "2026-12-07", "topic": None,
            "include_early": False, "override_defer": False, "limit": 10, "cursor": None, "commit": None,
        })
        ro_event = make_issue_event(self.fork_a_meta, ro_req, issue_number=1)
        code, res = execute_worker_event(store, ro_event, event_name="issues", actor="alice",
                                         ref="refs/heads/main", sha=TEMPLATE_SHA, run_id="10")
        self.assertEqual(code, 0)
        self.assertEqual(res["status"], "NOT_INITIALIZED")
        self.assertEqual(res["code"], "FORK_NOT_INITIALIZED")
        self.assertEqual(set(store.branches), {"main"})

        # Scheduled maintenance before initialization is a safe no-op
        sc_event = {"repository": {"id": 1001, "full_name": "alice/just-ielts-template", "private": False, "fork": True}}
        code, res = execute_worker_event(store, sc_event, event_name="schedule", actor="alice",
                                         ref="refs/heads/main", sha=TEMPLATE_SHA, run_id="11")
        self.assertEqual((code, res["status"]), (0, "NOT_INITIALIZED"))
        self.assertEqual(set(store.branches), {"main"})

        # Mutating start before initialization fails closed without creating branches
        start_pre = make_request("start", {
            "installation_id": "00000000-0000-4000-8000-000000000099",
            "session_id": SESSION, "base_revision": 0, "purpose": "Vocab",
        })
        code, res = execute_worker_event(
            store, make_issue_event(self.fork_a_meta, start_pre, issue_number=2),
            event_name="issues", actor="alice", ref="refs/heads/main", sha=TEMPLATE_SHA, run_id="12",
        )
        self.assertEqual((code, res["status"], res["code"]), (1, "NOT_SAVED", "FORK_NOT_INITIALIZED"))
        self.assertEqual(set(store.branches), {"main"})

        # First-use owner-authorized initialization succeeds
        init_req = make_init_request(1001, timezone=None, band_target=None, maintenance_authorized=None)
        init_event = make_issue_event(self.fork_a_meta, init_req, issue_number=3)
        code, res = execute_worker_event(store, init_event, event_name="issues", actor="alice",
                                         ref="refs/heads/main", sha=TEMPLATE_SHA, run_id="13")
        self.assertEqual(code, 0)
        self.assertEqual(res["status"], "INITIALIZED")
        self.assertFalse(res["recovered"])
        self.assertEqual(res["revision"], 0)
        self.assertEqual(res["sequence"], 0)
        self.assertEqual(transport_status(res), "VERIFIED")
        inst_id = res["installation_id"]
        UUID(inst_id)
        self.assertEqual(set(store.branches), {"main", CONTENT_BRANCH, STATE_BRANCH})
        profile = record(store, store.head(), PROFILE)
        self.assertEqual((profile["timezone"], profile["band_target"], profile["maintenance_authorized"]),
                         ("UTC", 7.5, True))
        self.assertEqual(record(store, store.head(), ACTIVE), {"session": None})
        self.assertEqual(record(store, store.head(), CHECKPOINT), {"checkpoint": None})
        self.assertEqual(store.paths(store.head(), "progress/observations/"), [])
        self.assertEqual(store.paths(store.head(), "progress/receipts/"), [])

        # Repeated initialization on a NEW issue returns ALREADY_INITIALIZED with identical installation_id & state SHA
        state_before = store.head()
        content_before = store.branches[CONTENT_BRANCH]
        init_req2 = make_init_request(1001, request_id="00000000-0000-4000-8000-000000000702")
        code, res2 = execute_worker_event(
            store, make_issue_event(self.fork_a_meta, init_req2, issue_number=4),
            event_name="issues", actor="alice", ref="refs/heads/main", sha=TEMPLATE_SHA, run_id="14",
        )
        self.assertEqual(code, 0)
        self.assertEqual(res2["status"], "ALREADY_INITIALIZED")
        self.assertEqual(res2["installation_id"], inst_id)
        self.assertEqual(store.head(), state_before)
        self.assertEqual(store.branches[CONTENT_BRANCH], content_before)

        # Replay on same issue #3 is suppressed
        code, replay_res = execute_worker_event(store, init_event, event_name="issues", actor="alice",
                                                ref="refs/heads/main", sha=TEMPLATE_SHA, run_id="15")
        self.assertEqual((code, replay_res["transport_status"]), (0, "TERMINAL_REPLAY_SKIPPED"))

    def test_concurrent_and_partial_initialization_recovery_and_corrupt_fail_closed(self):
        # Concurrent initialization race: second worker recovers winning installation_id
        store = ForkMemoryStore(self.fork_a_meta, template_cfg=self.cfg)
        winner = {}
        req_a = make_init_request(1001, request_id="00000000-0000-4000-8000-000000000711")
        req_b = make_init_request(1001, request_id="00000000-0000-4000-8000-000000000712")
        store.before_init_push = lambda: winner.update(initialize_fork(store, req_a["payload"]))
        res_b = initialize_fork(store, req_b["payload"])
        self.assertEqual(winner["status"], "INITIALIZED")
        self.assertEqual(res_b["status"], "ALREADY_INITIALIZED")
        self.assertEqual(res_b["installation_id"], winner["installation_id"])

        # Partial init Case 3: learning-state exists, learning-content missing -> recover preserving state ID
        store3 = ForkMemoryStore(self.fork_a_meta, template_cfg=self.cfg)
        existing_id = "00000000-0000-4000-8000-000000000733"
        store3.create_initial_branches(
            TEMPLATE_SHA, None, init_files(existing_id, "Asia/Bangkok", maintenance=True),
            create_content=False, create_state=True,
        )
        state_sha_before = store3.head()
        res3 = initialize_fork(store3, req_a["payload"])
        self.assertEqual((res3["status"], res3["recovered"], res3["installation_id"]), ("INITIALIZED", True, existing_id))
        self.assertEqual(store3.head(), state_sha_before)
        self.assertIn(CONTENT_BRANCH, store3.branches)

        # Partial init Case 4: learning-content exists, learning-state missing -> recover preserving content ID
        store4 = ForkMemoryStore(self.fork_a_meta, template_cfg=self.cfg)
        existing_id4 = "00000000-0000-4000-8000-000000000744"
        store4.create_initial_branches(
            TEMPLATE_SHA,
            {SOURCE: canonical({"installation_id": existing_id4, "upstream": TEMPLATE_REPO,
                                "template_repository_id": TEMPLATE_ID, "commit": TEMPLATE_SHA})},
            None, create_content=True, create_state=False,
        )
        content_sha_before = store4.branches[CONTENT_BRANCH]
        res4 = initialize_fork(store4, req_a["payload"])
        self.assertEqual((res4["status"], res4["recovered"], res4["installation_id"]), ("INITIALIZED", True, existing_id4))
        self.assertEqual(store4.branches[CONTENT_BRANCH], content_sha_before)
        self.assertIn(STATE_BRANCH, store4.branches)

        # Corrupt partial state fails closed without overwriting
        store_bad = ForkMemoryStore(self.fork_a_meta, template_cfg=self.cfg)
        store_bad.branches[STATE_BRANCH] = "c" * 40
        store_bad.snapshots["c" * 40] = {MANIFEST: b'{"broken":true}', PROFILE: b'{}'}
        with self.assertRaisesRegex(ValueError, "PARTIAL_INITIALIZATION_INVALID_STATE"):
            initialize_fork(store_bad, req_a["payload"])
        self.assertEqual(store_bad.branches[STATE_BRANCH], "c" * 40)

        # Mismatched installation IDs between existing branches fail closed
        store_mismatch = ForkMemoryStore(self.fork_a_meta, template_cfg=self.cfg)
        store_mismatch.create_initial_branches(
            TEMPLATE_SHA,
            {SOURCE: canonical({"installation_id": existing_id4, "upstream": TEMPLATE_REPO,
                                "template_repository_id": TEMPLATE_ID, "commit": TEMPLATE_SHA})},
            init_files(existing_id, "UTC", maintenance=True),
            create_content=True, create_state=True,
        )
        with self.assertRaisesRegex(ValueError, "INCOMPATIBLE_INSTALLATION_STATE"):
            initialize_fork(store_mismatch, req_a["payload"])

        # Invalid initialization authorization (wrong repo ID, wrong template ID, bad source commit, bad timezone)
        with self.assertRaisesRegex(ValueError, "REPOSITORY_ID_MISMATCH"):
            authorize_initialize(make_init_request(9999), store)
        with self.assertRaisesRegex(ValueError, "APPROVED_TEMPLATE_PARENT_REQUIRED"):
            authorize_initialize(make_init_request(1001, template_id=8888), store)
        with self.assertRaisesRegex(ValueError, "INVALID_INITIALIZATION_PROFILE"):
            authorize_initialize(make_init_request(1001, timezone="Mars/Olympus"), store)

    # --- 3. Owner-Only Authorization & Cross-Fork Isolation & End-to-End Save ---
    def test_owner_authorization_cross_fork_isolation_and_full_save_lifecycle(self):
        store_a = ForkMemoryStore(self.fork_a_meta, template_cfg=self.cfg)
        store_b = ForkMemoryStore(self.fork_b_meta, template_cfg=self.cfg)

        # Initialize both independent forks
        _, init_a = execute_worker_event(
            store_a, make_issue_event(self.fork_a_meta, make_init_request(1001), issue_number=1),
            event_name="issues", actor="alice", ref="refs/heads/main", sha=TEMPLATE_SHA,
        )
        _, init_b = execute_worker_event(
            store_b, make_issue_event(self.fork_b_meta, make_init_request(1002), issue_number=1),
            event_name="issues", actor="bob", ref="refs/heads/main", sha=TEMPLATE_SHA,
        )
        id_a, id_b = init_a["installation_id"], init_b["installation_id"]
        self.assertNotEqual(id_a, id_b)
        self.assertNotEqual(store_a.repository_id, store_b.repository_id)

        # Non-owner issue on Fork A rejected before mutation
        state_a0 = store_a.head()
        start_a = make_request("start", {"installation_id": id_a, "session_id": SESSION, "base_revision": 0, "purpose": "Vocab"})
        stranger_issue = make_issue_event(self.fork_a_meta, start_a, actor_login="bob", actor_id=502,
                                          author_association="NONE", issue_number=2)
        code, res = execute_worker_event(store_a, stranger_issue, event_name="issues", actor="bob",
                                         ref="refs/heads/main", sha=TEMPLATE_SHA)
        self.assertEqual((code, res["status"], res["code"]), (1, "NOT_SAVED", "OWNER_ISSUE_REQUIRED"))
        self.assertEqual(store_a.head(), state_a0)

        # Pull request disguised as issue rejected
        pr_issue = make_issue_event(self.fork_a_meta, start_a, issue_number=3, is_pr=True)
        code, res = execute_worker_event(store_a, pr_issue, event_name="issues", actor="alice",
                                         ref="refs/heads/main", sha=TEMPLATE_SHA)
        self.assertEqual((code, res["code"]), (1, "OWNER_ISSUE_REQUIRED"))
        self.assertEqual(store_a.head(), state_a0)

        # Untrusted pull_request_target event rejected
        code, res = execute_worker_event(store_a, pr_issue, event_name="pull_request_target", actor="alice",
                                         ref="refs/heads/main", sha=TEMPLATE_SHA)
        self.assertEqual((code, res["code"]), (1, "UNSUPPORTED_EVENT"))

        # Cross-fork request: Fork A's installation_id sent to Fork B by Bob is rejected with INSTALLATION_SCOPE
        state_b0 = store_b.head()
        cross_event = make_issue_event(self.fork_b_meta, start_a, issue_number=2)
        code, res = execute_worker_event(store_b, cross_event, event_name="issues", actor="bob",
                                         ref="refs/heads/main", sha=TEMPLATE_SHA)
        self.assertEqual((code, res["code"]), (1, "INSTALLATION_SCOPE"))
        self.assertEqual(store_b.head(), state_b0)

        # Non-owner retry comment on owner's issue rejected
        stranger_retry = make_retry_event(
            self.fork_a_meta, start_a, retry_digest_val=start_a["approved_digest"],
            commenter_login="bob", commenter_id=502, commenter_assoc="NONE", issue_number=4,
        )
        code, res = execute_worker_event(store_a, stranger_retry, event_name="issue_comment", actor="bob",
                                         ref="refs/heads/main", sha=TEMPLATE_SHA)
        self.assertEqual((code, res["code"]), (1, "OWNER_RETRY_REQUIRED"))
        self.assertEqual(store_a.head(), state_a0)

        # Owner starts & saves on Fork A
        code, res_start = execute_worker_event(
            store_a, make_issue_event(self.fork_a_meta, start_a, issue_number=5),
            event_name="issues", actor="alice", ref="refs/heads/main", sha=TEMPLATE_SHA, now=OPENED,
        )
        self.assertEqual((code, res_start["status"]), (0, "LOCKED"))

        rows_a = deepcopy(learning_rows())
        for row in rows_a:
            for src in row["source_refs"]:
                src["repository"] = "alice/just-ielts-template"
            if row["payload"].get("rubric_ref"):
                row["payload"]["rubric_ref"]["repository"] = "alice/just-ielts-template"
            row["timezone"] = "Asia/Bangkok"
            row["utc_offset_seconds"] = 7 * 3600
            row["local_date"] = datetime.fromisoformat(row["observed_at"]).astimezone(
                __import__("zoneinfo").ZoneInfo("Asia/Bangkok")
            ).date().isoformat()
        save_a = make_request("save", {
            "installation_id": id_a, "session_id": SESSION, "base_revision": 1, "lock_generation": 1,
            "save_id": SAVE, "observations": rows_a, "checkpoint": "Review allocate in next chat",
        })
        code, res_save = execute_worker_event(
            store_a, make_issue_event(self.fork_a_meta, save_a, issue_number=6),
            event_name="issues", actor="alice", ref="refs/heads/main", sha=TEMPLATE_SHA, now=NOW,
        )
        self.assertEqual((code, res_save["status"]), (0, "SAVED"))
        self.assertEqual(res_save["receipt"]["installation_id"], id_a)
        self.assertEqual(record(store_a, store_a.head(), MANIFEST)["revision"], 2)
        self.assertEqual(record(store_a, store_a.head(), MANIFEST)["sequence"], 2)
        self.assertEqual(record(store_a, store_a.head(), ACTIVE), {"session": None})

        # Cross-fork source_refs (referencing Fork A from Fork B) rejected
        start_b = make_request("start", {"installation_id": id_b, "session_id": SESSION, "base_revision": 0, "purpose": "Vocab B"})
        execute_worker_event(store_b, make_issue_event(self.fork_b_meta, start_b, issue_number=3),
                             event_name="issues", actor="bob", ref="refs/heads/main", sha=TEMPLATE_SHA, now=OPENED)
        save_b_foreign_src = make_request("save", {
            "installation_id": id_b, "session_id": SESSION, "base_revision": 1, "lock_generation": 1,
            "save_id": SAVE, "observations": rows_a, "checkpoint": "Foreign source test",
        })
        state_b_after_start = store_b.head()
        code, res_foreign = execute_worker_event(
            store_b, make_issue_event(self.fork_b_meta, save_b_foreign_src, issue_number=4),
            event_name="issues", actor="bob", ref="refs/heads/main", sha=TEMPLATE_SHA, now=NOW,
        )
        self.assertEqual((code, res_foreign["code"]), (1, "SOURCE_REPO_SCOPE"))
        self.assertEqual(store_b.head(), state_b_after_start)

        # Repeated initialization after non-empty saves NEVER resets Fork A's progress
        state_a_saved = store_a.head()
        _, reinit = execute_worker_event(
            store_a, make_issue_event(self.fork_a_meta, make_init_request(1001, request_id="00000000-0000-4000-8000-000000000799"), issue_number=7),
            event_name="issues", actor="alice", ref="refs/heads/main", sha=TEMPLATE_SHA,
        )
        self.assertEqual((reinit["status"], reinit["installation_id"], reinit["revision"], reinit["sequence"]),
                         ("ALREADY_INITIALIZED", id_a, 2, 2))
        self.assertEqual(store_a.head(), state_a_saved)

    # --- 4. Content Synchronization Isolation ---
    def test_content_sync_from_template_isolates_state_and_runtime(self):
        v1_files = {
            "knowledge/vocabulary/topics/education_and_learning.json": b'{"module":"vocabulary","topic_id":"education_and_learning","items":[]}',
            "agent-runtime/core.md": b"# v1\n",
        }
        v2_files = {
            **v1_files,
            "knowledge/vocabulary/topics/new_topic.json": b'{"module":"vocabulary","topic_id":"new_topic","items":[]}',
            "agent-runtime/core.md": b"# v2 executable runtime change\n",
            "progress/manifest.json": b'{"evil":true}',
            ".github/workflows/evil.yml": b"name: evil\n",
        }
        store = ForkMemoryStore(
            self.fork_a_meta, template_cfg=self.cfg,
            template_commits={TEMPLATE_SHA: v1_files, TEMPLATE_SHA_V2: v2_files},
        )
        init_res = initialize_fork(store, make_init_request(1001)["payload"])
        inst_id = init_res["installation_id"]
        state_sha_before = store.head()

        # Unchanged upstream -> UP_TO_DATE
        up = store.sync("sync_preview", {"installation_id": inst_id}, inst_id)
        self.assertEqual(up["status"], "UP_TO_DATE")

        # Advance template main -> PREVIEW excludes runtime/workflow/progress, includes only knowledge/
        store.upstream_main = TEMPLATE_SHA_V2
        prev = store.sync("sync_preview", {"installation_id": inst_id}, inst_id)
        self.assertEqual(prev["status"], "PREVIEW")
        self.assertEqual(prev["changed"], 1)
        self.assertEqual(prev["excluded"], 3)
        self.assertEqual(prev["sample_paths"], ["knowledge/vocabulary/topics/new_topic.json"])

        # Apply sync -> updates learning-content only; learning-state untouched; runtime untouched
        synced = store.sync("sync", {
            "installation_id": inst_id,
            "upstream_commit": TEMPLATE_SHA_V2,
            "content_head": prev["content_head"],
        }, inst_id)
        self.assertEqual(synced["status"], "SYNCED")
        self.assertEqual(store.head(), state_sha_before)
        self.assertEqual(store.read(synced["commit"], "agent-runtime/core.md"), b"# v1\n")
        self.assertIsNone(store.read(synced["commit"], "progress/manifest.json", optional=True))

        # Cannot target learning-state for sync
        with self.assertRaisesRegex(ValueError, "CONTENT_BRANCH_REQUIRED"):
            sync(store, STATE_BRANCH, "sync_preview", {"installation_id": inst_id}, inst_id,
                 upstream=TEMPLATE_REPO, template_repository_id=TEMPLATE_ID)

        # Wrong upstream numeric ID rejected
        store.upstream_meta["id"] = 999999999
        with self.assertRaisesRegex(ValueError, "UPSTREAM_IDENTITY_MISMATCH"):
            store.sync("sync_preview", {"installation_id": inst_id}, inst_id)

    # --- 5. Workflow, Router, Template Config & Release Artifact Cleanliness ---
    def test_workflow_gates_router_init_and_clean_template_assembly(self):
        cfg = load_template_config()
        self.assertEqual(cfg["mode"], "public_fork")
        if (ROOT / "file_learning/TEMPLATE_README.md").is_file():
            self.assertEqual(cfg["template_repository"], TEMPLATE_REPO)
        else:
            self.assertRegex(cfg["template_repository"], r"^[A-Za-z0-9-]+/[A-Za-z0-9_.-]+$")

        wf = (ROOT / "file_learning/installation.yml").read_text(encoding="utf-8")
        self.assertIn("github.event.repository.fork == true", wf)
        self.assertIn("!github.event.repository.private", wf)
        self.assertNotIn("__REPOSITORY_ID__", wf)
        self.assertNotIn("IELTS_FILE_INSTALLATION_ID", wf)
        self.assertNotIn("pull_request_target", wf)

        # Router: tracked intent on uninitialized fork prepends INITIALIZE_FORK; read-only does not
        uninit_tracked = plan(["LEARN_VOCABULARY"], initialized=False)
        self.assertIn("agent-runtime/contracts/session.md", uninit_tracked["instructions"])
        uninit_ro = plan(["GET_PROGRESS"], initialized=False)
        self.assertEqual(uninit_ro["state"], ("progress/manifest.json", "progress/analytics/overview.json"))

        # Assemble clean template artifact from dev checkout, or audit directly if already inside assembled template
        if not (ROOT / "file_learning/TEMPLATE_README.md").is_file():
            self.assertTrue(audit_tree(ROOT)["clean"])
            return
        with TemporaryDirectory(prefix="ielts-tpl-test-") as tmp:
            out = Path(tmp) / "template"
            res = assemble_template(
                ROOT, out,
                template_repository=TEMPLATE_REPO,
                template_repository_id=TEMPLATE_ID,
                source_commit=TEMPLATE_SHA,
                init_git=True,
            )
            self.assertTrue(res["audit"]["clean"], res["audit"]["violations"])
            self.assertGreater(res["manifest"]["file_count"], 100)
            self.assertFalse((out / "progress").exists())
            self.assertFalse((out / "library").exists())
            self.assertFalse((out / "docs").exists())
            self.assertFalse((out / "manifest.json").exists())
            self.assertTrue((out / "SETUP.md").is_file())
            self.assertIn("Personal repository URL: https://github.com/<OWNER>/<PERSONAL_REPO>", (out / "SETUP.md").read_text())
            self.assertTrue((out / ".github/workflows/ielts-file-learning.yml").is_file())
            self.assertTrue((out / ".github/workflows/template-cleanliness.yml").is_file())
            branches = subprocess.run(
                ["git", "branch", "--format=%(refname:short)"], cwd=out, check=True, capture_output=True, text=True
            ).stdout.splitlines()
            self.assertEqual(branches, ["main"])
            # Negative audit check: injecting progress/ file fails audit
            (out / "progress").mkdir()
            (out / "progress/manifest.json").write_text("{}")
            bad = audit_tree(out)
            self.assertFalse(bad["clean"])
            self.assertTrue(any(v.startswith("FORBIDDEN_PREFIX:progress/") for v in bad["violations"]))

    # --- 6. Real Local Git Atomic Ref-Creation Race Test ---
    def test_real_git_atomic_empty_lease_rejects_concurrent_branch_creation(self):
        with TemporaryDirectory(prefix="ielts-git-race-") as tmp:
            base = Path(tmp)
            bare = base / "remote.git"
            work = base / "work"
            cenv = commit_env()
            subprocess.run(["git", "init", "--bare", str(bare)], check=True, capture_output=True)
            subprocess.run(["git", "init", "-b", "main", str(work)], check=True, capture_output=True)
            (work / "README.md").write_text("template\n")
            subprocess.run(["git", "add", "."], cwd=work, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-m", "init"], cwd=work, env=cenv, check=True, capture_output=True)
            main_sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=work, check=True, capture_output=True, text=True).stdout.strip()
            subprocess.run(["git", "push", str(bare), "main:refs/heads/main"], cwd=work, check=True, capture_output=True)

            # Build two orphan commits and push atomically with empty lease
            t1 = subprocess.run(["git", "write-tree"], cwd=work, check=True, capture_output=True, text=True).stdout.strip()
            c1 = subprocess.run(["git", "commit-tree", t1, "-p", main_sha, "-m", "content"], cwd=work, env=cenv, check=True, capture_output=True, text=True).stdout.strip()
            c2 = subprocess.run(["git", "commit-tree", t1, "-m", "state"], cwd=work, env=cenv, check=True, capture_output=True, text=True).stdout.strip()

            p1 = subprocess.run(
                ["git", "push", "--atomic",
                 "--force-with-lease=refs/heads/learning-content:",
                 "--force-with-lease=refs/heads/learning-state:",
                 str(bare), f"{c1}:refs/heads/learning-content", f"{c2}:refs/heads/learning-state"],
                cwd=work, capture_output=True, text=True,
            )
            self.assertEqual(p1.returncode, 0, p1.stderr)

            # Second concurrent attempt with empty lease MUST fail atomically without overwriting
            c3 = subprocess.run(["git", "commit-tree", t1, "-m", "state2"], cwd=work, env=cenv, check=True, capture_output=True, text=True).stdout.strip()
            p2 = subprocess.run(
                ["git", "push", "--atomic",
                 "--force-with-lease=refs/heads/learning-content:",
                 "--force-with-lease=refs/heads/learning-state:",
                 str(bare), f"{c1}:refs/heads/learning-content", f"{c3}:refs/heads/learning-state"],
                cwd=work, capture_output=True, text=True,
            )
            self.assertNotEqual(p2.returncode, 0)
            actual_state = subprocess.run(
                ["git", "--git-dir", str(bare), "rev-parse", "refs/heads/learning-state"],
                check=True, capture_output=True, text=True,
            ).stdout.strip()
            self.assertEqual(actual_state, c2)


if __name__ == "__main__":
    unittest.main()
