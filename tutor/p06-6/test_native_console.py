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


if __name__ == "__main__":
    unittest.main()
