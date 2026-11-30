"""Offline bridge tests using a deliberately simple private fake."""
import unittest

from bridge import MAX_PRIVATE_BYTES, NativeBridge


class Fake:
    def __init__(self):
        self.calls = []
        self.submission = self

    def learner_action(self, *args, **kwargs):
        self.calls.append("action")
        return {"status": "OK", "observation": {"observation_id": "native-id"}}

    def route(self, candidate):
        self.calls.append("route")
        return {"status": "OK", "pages": ["private"], "proposal": {"secret": "private"}}

    def validate(self, observation_id, proposal):
        self.calls.append(("validate", observation_id))
        return {"status": "VALIDATED"}

    def prepare_save(self, action_id, **kwargs):
        self.calls.append("prepare")
        return {"status": "PENDING", "session_id": "session", "manifest": {"exact": True},
                "proposal_digest": "digest"}

    def confirm(self, *args, **kwargs):
        self.calls.append("confirm")
        return {"status": "REGISTERED", "manifest_id": "m", "manifest_digest": "digest"}

    def resume(self, reference):
        self.calls.append(("resume", reference))
        return {"status": "CLOSED_VERIFIED"}

    def recover_closed(self, session):
        self.calls.append(("recover", session))
        return {"status": "CLOSED_VERIFIED"}


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.fake = Fake()
        self.native = NativeBridge(self.fake, "session")
        self.model = self.native.model_callback()

    def test_model_only_returns_fixed_status(self):
        self.assertEqual(self.model({"name": "RESUME"}), {"status": "OK"})
        self.assertEqual(self.fake.calls, ["route"])

    def test_extra_or_oversized_proposal_rejected(self):
        for item in ({"name": "RESUME", "approved": True}, {"name": "x" * 5000}, []):
            self.assertEqual(self.model(item), {"status": "REJECTED"} if item != {"name": "x" * 5000}
                             else {"status": "UNAVAILABLE"})
        self.assertEqual(self.fake.calls, [])

    def test_unrecognized_status_is_not_echoed(self):
        self.fake.route = lambda _: {"status": "private text"}
        self.assertEqual(self.model(), {"status": "UNAVAILABLE"})

    def test_missing_and_wrong_confirmation_never_delegate(self):
        self.assertEqual(self.native.confirm_save("c", "digest", approved=True)["status"], "REJECTED")
        self.native.prepare_save("a")
        self.assertEqual(self.native.confirm_save("c", "wrong", approved=True)["status"], "REJECTED")
        self.assertNotIn("confirm", self.fake.calls)

    def test_new_native_turn_invalidates_preview(self):
        self.native.prepare_save("a")
        self.native.action("b", "message")
        self.assertEqual(self.native.confirm_save("c", "digest", approved=True)["status"], "REJECTED")

    def test_preview_copy_and_one_shot_confirmation(self):
        preview = self.native.prepare_save("a")
        preview["proposal_digest"] = "changed"
        self.assertEqual(self.native.confirm_save("c", "digest", approved=True)["status"], "REGISTERED")
        self.assertEqual(self.native.confirm_save("c", "digest", approved=True)["status"], "REJECTED")
        self.assertEqual(self.fake.calls.count("confirm"), 1)
        self.assertEqual(self.native.resume_registered()["status"], "CLOSED_VERIFIED")
        self.assertEqual(self.fake.calls[-1][1], {"session_id": "session", "manifest_id": "m",
                                                "manifest_digest": "digest"})

    def test_native_observation_selection(self):
        self.assertEqual(self.native.validate_current({})["code"], "OBSERVATION_REQUIRED")
        self.native.action("a", "submit")
        self.native.validate_current({})
        self.assertIn(("validate", "native-id"), self.fake.calls)

    def test_private_oversize_and_failure_not_echoed(self):
        self.fake.prepare_save = lambda *a, **k: {"manifest": "x" * MAX_PRIVATE_BYTES}
        self.assertEqual(self.native.prepare_save("a")["code"], "BRIDGE_RESULT_UNAVAILABLE")
        self.assertEqual(self.native.confirm_save("c", "digest", approved=True)["status"], "REJECTED")
        def failed(*args, **kwargs):
            raise OSError("private canary")
        self.fake.route = failed
        self.assertEqual(self.model(), {"status": "UNAVAILABLE"})

    def test_restart_does_not_invent_reference(self):
        self.assertEqual(self.native.resume_registered()["code"], "EXACT_REFERENCE_REQUIRED")
        self.assertEqual(self.native.recover_closed()["status"], "CLOSED_VERIFIED")
        self.assertEqual(self.fake.calls, [("recover", "session")])


if __name__ == "__main__":
    unittest.main()
