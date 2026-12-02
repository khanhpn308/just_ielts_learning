import unittest
from pathlib import Path

import engine

SOURCE = "f" * 40
SESSION = "00000000-0000-4000-8000-000000000001"
SAVE = "00000000-0000-4000-8000-000000000002"
OBSERVATION = "00000000-0000-4000-8000-000000000003"
OTHER = "00000000-0000-4000-8000-000000000004"
MATERIAL = (Path(__file__).parent / "runtime/material.json").read_bytes()


class MemoryGit:
    def __init__(self):
        self.sha = "0" * 40
        self.commits = {self.sha: engine.initial()}
        self.reads = []
        self.offline_receipt = False
        self.stale = False

    def head(self):
        return self.sha

    def read(self, commit, path, optional=False):
        self.reads.append((commit, path))
        if path.startswith("fixture/receipts/") and self.offline_receipt:
            raise engine.Rejected("GITHUB_UNCERTAIN")
        if commit == SOURCE:
            assert path == "runtime/material.json"
            return MATERIAL
        docs = self.commits[commit]
        return docs.get(path) if optional else docs[path]

    def publish(self, expected_head, changes, title):
        engine.require(self.sha == expected_head and not self.stale, "STALE_HEAD")
        self.sha = f"{len(self.commits):040x}"
        self.commits[self.sha] = self.commits[expected_head] | changes
        return self.sha

    def receipt_commit(self, head, path):
        assert path in self.commits[head]
        return next(commit for commit, paths in self.commits.items() if path in paths)


class PilotTests(unittest.TestCase):
    def setUp(self):
        self.git = MemoryGit()

    def start(self, session=SESSION):
        args = {"operation": "start", "store": engine.STORE, "base_commit": self.git.head(), "session_id": session}
        return engine.process(self.git, args, SOURCE)

    def save_request(self, **changes):
        payload = {"store": engine.STORE, "base_commit": self.git.head(), "session_id": SESSION, "save_id": SAVE,
                       "observation_id": OBSERVATION, "item": "coherent", "outcome": "productive",
                       "answer": engine.parse(MATERIAL)["coherent"]["answer"]} | changes
        return {"operation": "save", "payload": payload, "approved_digest": engine.digest(payload)}

    def save(self, request=None):
        return engine.process(self.git, request or self.save_request(), SOURCE)

    def test_start_reads_only_overview_and_excludes_new_session(self):
        self.assertEqual(self.start()["status"], "ACTIVE")
        paths = [engine.PREFIX + name for name in engine.OVERVIEW]
        self.assertEqual([path for _, path in self.git.reads[:5]], paths)
        head = self.git.head()
        self.assertEqual(set(self.git.commits[head]), set(engine.initial()))
        self.assertEqual(self.git.commits[head]["fixture/history.jsonl"], b"")
        self.assertEqual(self.start()["commit"], head)
        with self.assertRaisesRegex(engine.Rejected, "ACTIVE_SESSION"):
            self.start(OTHER)

    def test_exact_save_and_retry(self):
        lock = self.start()["commit"]
        request = self.save_request()
        result = self.save(request)
        latest = result["commit"]
        self.assertEqual(latest, self.git.head())
        self.assertEqual(self.save(request), result)
        self.assertEqual(len(self.git.commits), 3)
        state = self.git.commits[latest]
        self.assertEqual(engine.parse(state["fixture/active-session.json"]), None)
        checkpoint = engine.parse(state["fixture/checkpoint.json"])
        self.assertEqual(engine.parse(state[checkpoint["receipt"]]), result["receipt"])
        due, = engine.parse(state["fixture/due.json"])
        self.assertEqual(engine.parse(state[due["path"]]),
                         {"item": "coherent", "level": 3, "stage": 0, "due": "2026-12-03"})
        self.assertEqual(self.git.commits[lock]["fixture/history.jsonl"], b"")
        changed = self.save_request(base_commit=lock, answer="Altered")
        with self.assertRaisesRegex(engine.Rejected, "RECEIPT_CONFLICT"):
            self.save(changed)

    def test_failure_leaves_state_unchanged(self):
        self.start()
        head = self.git.head()
        request = self.save_request()
        cases = [
            (request | {"approved_digest": "0" * 64}, "APPROVAL_MISMATCH"),
            (self.save_request(answer="unobserved"), "EVIDENCE_DENIED"),
            (self.save_request(base_commit="0" * 40), "STALE_HEAD"),
            (self.save_request(session_id=OTHER), "LOCK_MISMATCH"),
        ]
        for attempt, error in cases:
            with self.subTest(error=error), self.assertRaisesRegex(engine.Rejected, error):
                self.save(attempt)
        self.git.stale = True
        with self.assertRaisesRegex(engine.Rejected, "STALE_HEAD"):
            self.save(request)
        self.assertEqual(self.git.head(), head)
        self.git.stale = False
        self.git.commits[head]["fixture/due.json"] = b"null\n"
        with self.assertRaisesRegex(engine.Rejected, "PROJECTION_DRIFT"):
            self.save(request)
        self.assertEqual(self.git.head(), head)

    def test_interrupted_receipt_readback_recovers_exactly(self):
        self.start()
        request = self.save_request()
        original = self.git.publish

        def publish(*args):
            ref = original(*args)
            self.git.offline_receipt = True
            return ref

        self.git.publish = publish
        with self.assertRaisesRegex(engine.Rejected, "GITHUB_UNCERTAIN"):
            self.save(request)
        self.git.offline_receipt = False
        self.assertEqual(self.save(request)["commit"], self.git.head())
        self.assertEqual(len(self.git.commits), 3)

    def test_provider_rejects_stale_ref_and_concurrent_update(self):
        def failure(kind, message):
            return engine.canonical({"errors": [{"type": kind, "message": message,
                                                 "path": ["createCommitOnBranch"]}]})

        self.assertTrue(engine.stale_ref(failure("STALE_DATA", "Expected branch to point elsewhere")))
        message = f"is at {'a' * 40} but expected {'b' * 40}"
        self.assertTrue(engine.stale_ref(failure("FORBIDDEN", message)))
        self.assertFalse(engine.stale_ref(failure("FORBIDDEN", "No write access")))
        self.assertFalse(engine.stale_ref(b"network timeout"))

    def test_request_ingress_validation(self):
        owner = {"id": 5, "login": "owner"}
        repo = {"id": engine.REPOSITORY_ID, "full_name": engine.REPOSITORY,
                "private": True, "fork": False, "owner": owner}
        event = {"repository": repo, "sender": owner, "action": "opened",
                 "issue": {"user": owner, "title": "IELTS synthetic F00 request", "body": "{}"}}
        self.assertEqual(engine.request_from_event("issues", event, "refs/heads/main", "owner"), {})
        cases = [
            (event | {"repository": repo | {"private": False}}, "REPOSITORY_DENIED"),
            (event | {"sender": {"id": 6}}, "ACTOR_DENIED"),
            (event | {"action": "edited"}, "EVENT_DENIED"),
            (event | {"issue": event["issue"] | {"body": '{"id":1,"id":2}'}}, "DUPLICATE_KEYS"),
            (event | {"issue": event["issue"] | {"body": '{"x":NaN}'}}, "INVALID_NUMBER"),
        ]
        for changed, error in cases:
            with self.subTest(error=error), self.assertRaisesRegex(engine.Rejected, error):
                engine.request_from_event("issues", changed, "refs/heads/main", "owner")


if __name__ == "__main__":
    unittest.main()
