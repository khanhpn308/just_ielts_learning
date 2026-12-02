import unittest
from copy import deepcopy

from file_learning.github_worker import branch_request, retry_conflict, retry_request
from file_learning.records import canonical, digest
from file_learning.test_storage import request
from file_learning.transport import latency_report, prior_terminal, transport_status


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.owner = {"login": "owner", "id": 71}
        self.request = request("sync_preview")
        self.event = {"action": "created", "sender": self.owner,
                      "issue": {"title": "IELTS learning request", "user": self.owner,
                                "author_association": "OWNER", "body": canonical(self.request).decode()},
                      "comment": {"user": self.owner, "author_association": "OWNER",
                                  "body": canonical({"operation": "retry",
                                      "approved_digest": self.request["approved_digest"]}).decode()}}

    def test_retry_preserves_exact_request_and_requires_owner(self):
        self.assertEqual(retry_request(self.event, "owner", self.owner), self.request)
        for field, value in (("sender", {"login": "owner", "id": 99}), ("action", "edited")):
            with self.assertRaises(ValueError):
                retry_request(self.event | {field: value}, "owner", self.owner)
        changed = deepcopy(self.event)
        changed["comment"]["body"] = '{"operation":"retry","approved_digest":"' + "a"*64 + '"}'
        with self.assertRaisesRegex(ValueError, "RETRY_DIGEST_MISMATCH"):
            retry_request(changed, "owner", self.owner)
        with self.assertRaises(ValueError):
            retry_request(self.event, "stranger", self.owner)

    def test_completed_request_not_executed_again(self):
        bot = {"user": {"id": 41898282, "login": "github-actions[bot]", "type": "Bot"},
               "performed_via_github_app": {"slug": "github-actions"}}
        result = {"status": "UP_TO_DATE", "request_digest": digest(self.request)}
        comment = bot | {"body": canonical(result).decode()}
        self.assertEqual(prior_terminal([comment], self.request), result)
        self.assertIsNone(prior_terminal([comment | {"user": self.owner}], self.request))
        self.assertEqual(prior_terminal([bot | {"body": '{"status":"UP_TO_DATE"}'}],
                                       self.request)["status"], "LEGACY_TERMINAL")
        with self.assertRaisesRegex(ValueError, "REQUEST_BINDING_CONFLICT"):
            prior_terminal([comment], self.request | {"operation": "other"})
        self.assertIsNone(prior_terminal([bot | {"body": '{"status":"PENDING"}'}], self.request))

    def test_status_and_latency(self):
        self.assertEqual(transport_status(), "PENDING_TRIGGER")
        self.assertEqual(transport_status(matched_run="queued"), "RUNNING")
        self.assertEqual(transport_status({"status":"NOT_SAVED"}), "FAILED")
        self.assertEqual(transport_status({"status":"UP_TO_DATE"}), "VERIFIED")
        self.assertEqual(transport_status(matched_run="completed"), "UNKNOWN")
        rows = [{"request_at":"2026-12-02T16:24:33Z", "run_created_at":"2026-12-02T16:34:52Z",
                 "result_at":"2026-12-02T16:35:09Z"}]
        report = latency_report(rows)
        self.assertEqual(report["trigger_seconds"], {"n":1,"p50":619,"p95":619})
        self.assertEqual(report["worker_result_seconds"]["p95"], 17)
        self.assertEqual(latency_report([])["end_to_end_seconds"]["p95"], None)

    def test_direct_preview_contract_and_retry_event_filter(self):
        from file_learning.routing import ROOT, ROUTER
        contract = (ROOT / "agent-runtime/contracts/sync.md").read_text()
        self.assertIn("do not create an Issue", contract)
        self.assertIn("explicit update request", contract)
        self.assertIn("direct pinned source comparison", ROUTER["intents"]["SYNC_UPSTREAM"]["preview"])
        template = (ROOT / "file_learning/installation.yml").read_text()
        self.assertIn("issue_comment:", template)
        self.assertIn("cancel-in-progress: false", template)
        self.assertIn("contains(github.event.comment.body", template)

    def test_branch_gate_full_envelope_and_owner(self):
        from types import SimpleNamespace
        request = self.request
        sha = "f" * 40
        ref = f"refs/heads/ielts-request/12/{digest(request)}/1"
        issue = self.event["issue"] | {"number": 12}
        store = SimpleNamespace(metadata={"owner": self.owner, "default_branch": "main"},
                                repository="owner/private",
                                ref=lambda _: {"object": {"sha": sha}},
                                api_json=lambda _: issue)
        event = {"created": True, "deleted": False, "sender": self.owner, "ref": ref, "after": sha}
        self.assertEqual(branch_request(store, event, "owner", ref, sha), (12, request))
        for edited in (event | {"created": False}, event | {"deleted": True},
                       event | {"sender": self.owner | {"id": 999}}):
            with self.assertRaisesRegex(ValueError, "OWNER_BRANCH_REQUIRED"):
                branch_request(store, edited, "owner", ref, sha)
        bad = f"refs/heads/ielts-request/12/{'a'*64}/1"
        with self.assertRaisesRegex(ValueError, "REQUEST_BINDING_CONFLICT"):
            branch_request(store, event | {"ref": bad}, "owner", bad, sha)
        store.ref = lambda _: {"object": {"sha": "e"*40}}
        with self.assertRaisesRegex(ValueError, "TRUSTED_WORKFLOW_REF_REQUIRED"):
            branch_request(store, event, "owner", ref, sha)

    def test_same_save_concurrent_cas_and_lost_response(self):
        from file_learning.test_storage import INSTALLATION, OPENED, NOW, PersistenceTests
        case = PersistenceTests()
        case.setUp()
        store = case.store
        from file_learning.storage import process, record, ACTIVE, MANIFEST
        process(store, case.start, INSTALLATION, OPENED)
        outcomes = []
        store.before_publish = lambda: outcomes.append(process(store, case.save, INSTALLATION, NOW))
        result = retry_conflict(lambda: process(store, case.save, INSTALLATION, NOW))
        self.assertEqual(outcomes, [result])
        self.assertEqual(process(store, case.save, INSTALLATION, NOW), result)
        self.assertEqual(len(store.snapshots), 3)
        self.assertEqual(record(store, store.head(), MANIFEST)["sequence"], 2)
        self.assertEqual(record(store, store.head(), ACTIVE), {"session": None})

    def test_changed_binding_in_running_marker_fails_closed(self):
        bot = {"user": {"id": 41898282, "login": "github-actions[bot]", "type": "Bot"},
               "performed_via_github_app": {"slug": "github-actions"}}
        marker = bot | {"body": canonical({"status": "RUNNING", "request_digest": "a"*64}).decode()}
        with self.assertRaisesRegex(ValueError, "REQUEST_BINDING_CONFLICT"):
            prior_terminal([marker], self.request)

    def test_branch_and_issue_share_concurrency(self):
        from file_learning.routing import ROOT
        template = (ROOT / "file_learning/installation.yml").read_text()
        self.assertIn("branches: ['ielts-request/**']", template)
        self.assertIn("needs.branch_gate.outputs.issue_number", template)
        self.assertEqual(template.count("group: ielts-request-"), 2)
        self.assertIn("branch_gate.result == 'success'", template)
