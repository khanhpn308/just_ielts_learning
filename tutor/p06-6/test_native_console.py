import hashlib
import io
import json
import unittest

from native_console import review_save

MANIFEST = {"mode": "session_end"}
D = hashlib.sha256(json.dumps(MANIFEST, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class Fake:
    def __init__(self):
        self.calls = []
    def prepare_save(self, action):
        self.calls.append(("prepare", action))
        return {"status": "PENDING", "proposal_digest": D, "manifest": dict(MANIFEST)}
    def discard_save_review(self, digest):
        self.calls.append(("discard", digest))

    def confirm_save(self, action, digest, *, approved):
        self.calls.append(("confirm", digest, approved))
        return {"status": "REGISTERED"}


class NativeConsoleTests(unittest.TestCase):
    def setUp(self):
        self.native = Fake()
        self.writer = io.StringIO()

    def run_review(self, value):
        return review_save(self.native, "action", io.StringIO(value), self.writer)

    def test_approval_exact_review_registers_only(self):
        self.assertEqual(self.run_review("APPROVE " + D + "\n")["status"], "REGISTERED")
        rendered, _ = self.writer.getvalue().rsplit("\nType ", 1)
        self.assertEqual(json.loads(rendered)["proposal_digest"], D)
        self.assertEqual(self.native.calls, [("prepare", "action"), ("confirm", D, True), ("discard", D)])

    def test_decline_eof_wrong_digest_partial_and_extra_input(self):
        for value in ("DECLINE\n", "", "APPROVE " + "b" * 64 + "\n", "APPROVE " + D,
                      "APPROVE " + D + " extra\n", "yes\n", "APPROVE " + D.upper() + "\n"):
            self.native.calls.clear()
            with self.subTest(value=value):
                self.assertEqual(self.run_review(value)["status"], "REJECTED")
                self.assertEqual(self.native.calls, [("prepare", "action"), ("discard", D)])

    def test_display_failure_does_not_confirm(self):
        self.writer.close()
        self.assertEqual(self.run_review("APPROVE " + D + "\n")["status"], "PENDING")
        self.assertEqual(self.native.calls, [("prepare", "action"), ("discard", D)])

    def test_short_display_does_not_confirm(self):
        class Short:
            def write(self, text):
                return len(text) - 1
        self.writer = Short()
        self.assertEqual(self.run_review("APPROVE " + D + "\n")["status"], "PENDING")
        self.assertEqual(self.native.calls, [("prepare", "action"), ("discard", D)])

    def test_no_eligible_manifest(self):
        self.native.prepare_save = lambda _: {"status": "PENDING", "code": "ACTIVITY_PENDING"}
        self.assertEqual(self.run_review("APPROVE " + D + "\n")["status"], "PENDING")
        self.assertEqual(self.writer.getvalue(), "")
        self.assertEqual(self.native.calls, [])

    def test_changed_manifest_rejected_before_display(self):
        self.native.prepare_save = lambda _: {"proposal_digest": D, "manifest": {"mode": "manual"}}
        self.assertEqual(self.run_review("APPROVE " + D + "\n")["status"], "PENDING")
        self.assertEqual(self.writer.getvalue(), "")
        self.assertEqual(self.native.calls, [("discard", D)])

    def test_invalid_digest_not_displayed(self):
        self.native.prepare_save = lambda _: {"proposal_digest": "bad", "manifest": {}}
        self.assertEqual(self.run_review("APPROVE bad\n")["status"], "PENDING")
        self.assertEqual(self.writer.getvalue(), "")



class IndependentOperatorReviewTests(unittest.TestCase):
    """Offline negative controls for the operator review primitive only."""

    def setUp(self):
        from pathlib import Path
        import sys
        from uuid import UUID, uuid5
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pilot/chatgpt-issuer"))
        import operator_approval
        self.operator = operator_approval
        self.scope = {
            "owner_id": str(UUID(int=1)), "installation_id": str(UUID(int=2)),
            "auth_session_id": str(UUID(int=3)), "resource": self.operator.RESOURCE,
            "client": self.operator.CLIENT, "jwt_expiry": 2000000000,
        }
        action_id, approval_id, session = (str(UUID(int=i)) for i in (4, 5, 6))
        manifest = {
            "owner_id": self.scope["owner_id"], "installation_id": self.scope["installation_id"],
            "resource": self.scope["resource"], "session_id": session,
            "action_id": action_id, "initial_owner_revision": 0, "mode": "manual",
            "consent_basis": "explicit", "operation": "append_observations", "pending": [],
        }
        digest = hashlib.sha256(self.operator.canonical(manifest)).hexdigest()
        self.body = {
            "session_id": session, "action": {"id": action_id, "kind": "manual"},
            "confirmation": {"id": approval_id, "decision": "approved", "proposal_digest": digest},
            "grant_id": str(uuid5(UUID(approval_id), "p06-4-grant-v1:" + digest)),
            "opening": None, "manifest": manifest,
            "expected_activity_revision": 0, "expected_activity_digest": "a" * 64,
        }
        self.writer = io.StringIO()
        self.stored = []
        self.store = lambda *args: self.stored.append(args)

    def request_digest(self):
        return self.operator.prepare(self.scope, self.body)[1]

    def review(self, text):
        return self.operator.review(self.scope, self.body, io.StringIO(text), self.writer, self.store)

    def test_exact_envelope_and_confirmation(self):
        digest = self.request_digest()
        self.assertTrue(self.review("APPROVE " + digest + "\n"))
        self.assertEqual(self.stored, [(self.scope, self.body, 0)])
        rendered = self.writer.getvalue().split("\nRequest digest: ", 1)[0]
        self.assertEqual(json.loads(rendered), {"scope": self.scope, "body": self.body})

    def test_negative_operator_responses_never_store(self):
        digest = self.request_digest()
        for text in ("DECLINE\n", "", "yes\n", "APPROVE " + "0" * 64 + "\n",
                     "APPROVE " + digest, "APPROVE " + digest + " extra\n"):
            with self.subTest(response=text):
                self.assertFalse(self.review(text))
                self.assertEqual(self.stored, [])

    def test_manifest_digest_is_not_full_request_digest(self):
        self.assertFalse(self.review("APPROVE " + self.body["confirmation"]["proposal_digest"] + "\n"))
        self.assertEqual(self.stored, [])

    def test_scope_change_invalidates_previous_request_digest(self):
        digest = self.request_digest()
        self.scope["jwt_expiry"] += 1
        self.assertNotEqual(self.request_digest(), digest)
        self.assertFalse(self.review("APPROVE " + digest + "\n"))
        self.assertEqual(self.stored, [])

    def test_activity_change_invalidates_previous_request_digest(self):
        digest = self.request_digest()
        self.body["expected_activity_digest"] = "b" * 64
        self.assertNotEqual(self.request_digest(), digest)
        self.assertFalse(self.review("APPROVE " + digest + "\n"))
        self.assertEqual(self.stored, [])

    def test_changed_manifest_rejected_before_display(self):
        self.body["manifest"]["initial_owner_revision"] = 1
        with self.assertRaises(ValueError):
            self.review("DECLINE\n")
        self.assertEqual(self.writer.getvalue(), "")
        self.assertEqual(self.stored, [])

    def test_short_display_and_flush_error_do_not_store(self):
        class Short:
            def write(self, text):
                return len(text) - 1
        class BrokenFlush(io.StringIO):
            def flush(self):
                raise OSError("synthetic display failure")
        reader = io.StringIO("APPROVE " + self.request_digest() + "\n")
        self.assertFalse(self.operator.review(self.scope, self.body, reader, Short(), self.store))
        with self.assertRaises(OSError):
            self.operator.review(self.scope, self.body, reader, BrokenFlush(), self.store)
        self.assertEqual(self.stored, [])
        self.assertEqual(reader.tell(), 0)

    def test_review_freezes_displayed_document(self):
        original, digest, revision = self.operator.prepare(self.scope, self.body)
        body = self.body
        scope = self.scope
        class ChangingReader:
            def readline(self, size):
                body["manifest"]["mode"] = "auto"
                scope["jwt_expiry"] += 1
                return "APPROVE " + digest + "\n"
        self.assertTrue(self.operator.review(self.scope, self.body, ChangingReader(), self.writer, self.store))
        self.assertEqual(self.stored, [(original["scope"], original["body"], revision)])


class PrivateSaveWorkflowTests(unittest.TestCase):
    def test_declined_review_does_not_execute(self):
        from unittest.mock import patch
        from save_orchestration import save_from_private_review
        refusal = {"status": "REJECTED", "code": "NATIVE_APPROVAL_NOT_RECEIVED"}
        with patch("save_orchestration.register_save", return_value=refusal), \
                patch("save_orchestration.resume_save") as resume:
            self.assertEqual(save_from_private_review(None, None, "session", "action", None, None), refusal)
            resume.assert_not_called()

    def test_registered_review_executes_exact_reference_only(self):
        from unittest.mock import patch
        from save_orchestration import save_from_private_review
        ref, manifest = {"manifest_id": "fixture"}, {"required_event_ids": ["fixture"]}
        registered = {"status": "REGISTERED", "reference": ref, "reviewed_manifest": manifest}
        with patch("save_orchestration.register_save", return_value=registered), \
                patch("save_orchestration.resume_save", return_value={"status": "PENDING"}) as resume:
            result = save_from_private_review("native", "reader", "session", "action", None, None)
            resume.assert_called_once_with("native", "reader", ref, manifest, execute=True)
            self.assertEqual(result, {"status": "PENDING", "reference": ref, "reviewed_manifest": manifest})

    def test_verified_save_prepares_presentation_from_private_manifest(self):
        from unittest.mock import patch
        from save_orchestration import save_from_private_review
        ref, manifest = {"manifest_id": "fixture"}, {"required_event_ids": ["fixture"]}
        registered = {"status": "REGISTERED", "reference": ref, "reviewed_manifest": manifest}
        verified = {"status": "SAVE_VERIFIED", "reference": ref}
        presentation = {"status": "VERIFIED_SAVE"}
        with patch("save_orchestration.register_save", return_value=registered), \
                patch("save_orchestration.resume_save", return_value=verified), \
                patch("save_orchestration.hosted_ui_result", return_value=presentation) as present:
            result = save_from_private_review(None, None, "session", "action", None, None)
            present.assert_called_once_with(verified, ref, manifest)
            self.assertEqual(result, {**verified, "presentation": presentation})

    def test_presentation_requires_verified_hosted_receipts(self):
        from uuid import UUID
        from planning import VERSION, digest
        from save_orchestration import hosted_ui_result
        session, event, manifest_id = (str(UUID(int=i)) for i in (1, 2, 3))
        entry = {"event_id": event, "session_id": session, "expected_revision": 0,
                 "policy_version": "learning-policy-v1"}
        manifest = {"version": VERSION, "session_id": session, "mode": "manual",
                    "consent_basis": "explicit", "resource": "urn:ielts:r04:hosted-pilot",
                    "initial_owner_revision": 0, "required_event_ids": [event],
                    "batches": [{"document": {"events": [entry]}}]}
        ref = {"session_id": session, "manifest_id": manifest_id, "manifest_digest": digest(manifest)}
        receipt = {"event_id": event, "committed_revision": 1,
                   "policy_version": "learning-policy-v1", "status": "committed"}
        result = {"status": "SAVE_VERIFIED", "reference": ref, "receipts": [receipt], "revision": 1}
        shown = hosted_ui_result(result, ref, manifest)
        self.assertEqual(shown["status"], "VERIFIED_SAVE")
        self.assertEqual(shown["receipt"]["events"], [event])
        for wrong in (dict(result, status="REGISTERED"), dict(result, receipts=[]),
                      dict(result, revision=0), dict(result, receipts=[dict(receipt, event_id=session)])):
            self.assertFalse(hosted_ui_result(wrong, ref, manifest)["persisted"])
        local = dict(manifest, resource="urn:ielts:p06-4:local")
        local_ref = dict(ref, manifest_digest=digest(local))
        self.assertFalse(hosted_ui_result(dict(result, reference=local_ref), local_ref, local)["persisted"])


if __name__ == "__main__":
    unittest.main()
