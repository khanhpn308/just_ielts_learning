"""Deterministic capability inventory tests; no credentials or transport."""
import unittest
from dataclasses import FrozenInstanceError

from capabilities import Decision, Operation, Status, Target, inventory, preflight


class CapabilityTests(unittest.TestCase):
    def test_all_targets_and_operations_are_bounded(self):
        rows = inventory()
        self.assertEqual(len(rows), 49)
        self.assertEqual(len({(t, o) for t, o, _ in rows}), 49)

    def test_no_historical_or_prototype_evidence_is_live_authority(self):
        for target, operation, decision in inventory():
            with self.subTest(target=target, operation=operation):
                self.assertFalse(decision.live_learner_access)

    def test_all_live_operations_blocked(self):
        for target in Target:
            for operation in Operation:
                if operation in (Operation.LEGACY_LEARNING, Operation.TRANSPORT_DIAGNOSTIC):
                    continue
                with self.subTest(target=target, operation=operation):
                    self.assertEqual(preflight(target, operation).status, Status.BLOCKED)

    def test_chatgpt_transport_is_not_read_or_write_proof(self):
        target = Target.CHATGPT_PROJECT
        self.assertEqual(preflight(target, Operation.TRANSPORT_DIAGNOSTIC).reason,
                         "TRANSPORT_DEMO_ONLY")
        self.assertEqual(preflight(target, Operation.AUTHORITATIVE_READ).status, Status.BLOCKED)

    def test_codex_local_is_not_codex_hosted(self):
        self.assertEqual(preflight(Target.CODEX_LOCAL, Operation.TRANSPORT_DIAGNOSTIC).status,
                         Status.HISTORICAL_ONLY)
        self.assertEqual(preflight(Target.CODEX_HOSTED, Operation.TRANSPORT_DIAGNOSTIC).status,
                         Status.DOCUMENTED_ONLY)

    def test_gemini_targets_are_separate(self):
        self.assertNotEqual(preflight(Target.GEMINI_CHAT, Operation.TRANSPORT_DIAGNOSTIC).reason,
                            preflight(Target.GEMINI_CLI, Operation.TRANSPORT_DIAGNOSTIC).reason)

    def test_legacy_fallback_only_on_known_existing_workflows(self):
        allowed = {t for t in Target
                   if preflight(t, Operation.LEGACY_LEARNING).status is Status.LEGACY_ONLY}
        self.assertEqual(allowed, {Target.CHATGPT_PROJECT, Target.CODEX_LOCAL})

    def test_unknown_or_untyped_input_fails_closed(self):
        for value in (None, "", "chatgpt-project", {}, True, 1):
            self.assertEqual(preflight(value, Operation.DURABLE_SAVE).status, Status.BLOCKED)
            self.assertEqual(preflight(Target.CODEX_LOCAL, value).status, Status.BLOCKED)

    def test_decisions_immutable_and_no_positive_authority_constructor(self):
        d = Decision(Status.HISTORICAL_ONLY, "LOOPBACK_READ_PROOF_ONLY")
        with self.assertRaises(FrozenInstanceError):
            d.status = Status.LEGACY_ONLY
        self.assertFalse(d.live_learner_access)


if __name__ == "__main__":
    unittest.main()
