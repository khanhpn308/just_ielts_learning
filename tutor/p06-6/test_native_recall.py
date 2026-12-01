import io
import json
import unittest
from uuid import uuid4

from native_recall import capture_recall
from evidence import ERROR_SCOPE, event_id, Rejected


class FakeCatalog:
    key = "synthetic|noun|one"
    introduction = {"pos": "noun", "sense_key": "one"}
    expression = "correct form"
    source = {"source_id": "synthetic"}
    def __init__(self, native):
        self.native = native
        self.calls = []

    def objective_outcome(self, response, mode):
        assert self.native.calls[-1][1] == "submit"
        self.calls.append((response, mode))
        if response == "unknown":
            raise Rejected("SEMANTIC_VALIDATION_UNAVAILABLE", "PENDING")
        if response == "wrong form":
            return "failed", True
        return ("failed" if response == "no recall" else "assisted" if mode == "assisted" else "recalled"), False


class Native:
    def __init__(self):
        self.exercise = str(uuid4())
        self.calls = []
        self.proposals = []
        self.source = FakeCatalog.source
        self.bad = None

    def action(self, action, kind, **kwargs):
        self.calls.append((action, kind, kwargs))
        if kind in {"begin_recall", "hinted_recall"}:
            self.mode = "assisted" if kind == "hinted_recall" else "independent"
            if self.bad == "presentation":
                return {"status": "PENDING"}
            return {"status": "AWAITING_RESPONSE", "stage": "AWAITING_RESPONSE",
                    "exercise_id": self.exercise, "prompt": "Fill the blank."}
        if self.bad == "durable":
            return {"status": "PENDING"}
        return {"status": "OBSERVED", "observation": {
            "observation_id": action, "exercise_id": self.exercise, "action": "submit",
            "mode": "teaching" if self.bad == "binding" else self.mode, "source": self.source,
            "session_id": str(uuid4()), "observed_at": "2026-12-01T01:00:00Z",
            "local_date": "2026-12-01", "timezone": "Asia/Ho_Chi_Minh", "utc_offset_seconds": 25200,
        }}

    def validate_current(self, proposal):
        self.proposals.append(proposal)
        if self.bad == "validator":
            return {"status": "REJECTED"}
        action = self.calls[-1][0]
        return {"status": "VALIDATED", "write_authorized": self.bad == "write",
                "attestation": {"scope": ERROR_SCOPE if proposal["event"]["event_type"] == "ERROR_OBSERVED" else "OBJECTIVE_EXACT_FORM", "observation_id": action,
                                "event_id": event_id(action)}}


class RecallTests(unittest.TestCase):
    def setUp(self):
        self.native = Native()
        self.catalog = FakeCatalog(self.native)
        self.writer = io.StringIO()
        self.intro = str(uuid4())

    def run_capture(self, answer, **kwargs):
        return capture_recall(self.native, io.StringIO(answer), self.writer,
                              catalog=self.catalog, introduction=self.intro, revision=4, **kwargs)

    def test_prompt_displayed_before_read_and_answer_key_access(self):
        case = self
        class Reader:
            def readline(self, size):
                case.assertEqual(size, 1002)
                case.assertEqual(json.loads(case.writer.getvalue().split("\nEnter ")[0]),
                                 {"mode": "independent", "prompt": "Fill the blank."})
                case.assertEqual([c[1] for c in case.native.calls], ["begin_recall"])
                case.assertEqual(case.catalog.calls, [])
                return "actual response\n"
        result = capture_recall(self.native, Reader(), self.writer, catalog=self.catalog,
                                introduction=self.intro, revision=4)
        self.assertEqual(result["outcome"], "recalled")
        self.assertIs(result["write_authorized"], False)
        self.assertEqual(self.native.calls[-1][2]["text"], "actual response")
        self.assertNotIn("actual response", json.dumps(result))
        event = self.native.proposals[0]["event"]
        self.assertEqual(event["expected_revision"], 4)
        self.assertEqual(event["payload"]["assistance"], "none")

    def test_assisted(self):
        result = self.run_capture("response\n", hinted=True)
        self.assertEqual(result["outcome"], "assisted")
        self.assertEqual(self.native.proposals[0]["event"]["payload"]["assistance"], "hint")

    def test_failed(self):
        self.assertEqual(self.run_capture("no recall\n")["outcome"], "failed")

    def test_decline(self):
        self.assertEqual(self.run_capture("DECLINE\n")["status"], "REJECTED")
        self.assertEqual(len(self.native.calls), 1)
        self.assertEqual(self.catalog.calls, [])

    def test_invalid_input(self):
        for answer in ("", "partial", "\n", "  \n", "a\0b\n", "a" * 1001 + "\n", "é" * 501 + "\n"):
            with self.subTest(answer_length=len(answer)):
                self.native.calls.clear()
                self.assertEqual(self.run_capture(answer)["status"], "PENDING")
                self.assertEqual(len(self.native.calls), 1)
        self.assertEqual(self.catalog.calls, [])

    def test_display_failure(self):
        self.writer.close()
        self.assertEqual(self.run_capture("response\n")["status"], "PENDING")
        self.assertEqual(len(self.native.calls), 1)
        self.assertEqual(self.catalog.calls, [])

    def test_unsupported_answer_not_fabricated_failure(self):
        self.assertEqual(self.run_capture("unknown\n")["status"], "PENDING")
        self.assertEqual(self.native.proposals, [])

    def test_missing_presentation_or_capture_binding(self):
        for bad in ("presentation", "durable", "binding"):
            self.native.bad = bad
            self.assertEqual(self.run_capture("response\n")["status"], "PENDING")
        self.assertEqual(self.catalog.calls, [])
        self.assertEqual(self.native.proposals, [])

    def test_validator_rejection_or_write_claim(self):
        for bad in ("validator", "write"):
            self.native.bad = bad
            self.assertEqual(self.run_capture("response\n")["status"], "PENDING")

    def test_explicit_synthetic_error_does_not_change_ordinary_recall(self):
        group = str(uuid4())
        result = self.run_capture("wrong form\n", synthetic_error_group=group, synthetic_error_category="fixture")
        self.assertEqual(result["status"], "VALIDATED")
        event = self.native.proposals[-1]["event"]
        self.assertEqual(event["event_type"], "ERROR_OBSERVED")
        self.assertEqual(event["policy_version"], "p03-synthetic-v1")
        self.assertEqual(event["payload"]["group_id"], group)
        self.assertEqual(event["payload"]["error_id"], event["event_id"])
        self.assertNotIn("original_answer", event["payload"])
        ordinary = self.run_capture("wrong form\n")
        self.assertEqual(ordinary["status"], "VALIDATED")
        self.assertEqual(self.native.proposals[-1]["event"]["event_type"], "ITEM_ASSESSED")

    def test_error_only_requires_actual_mismatch_and_explicit_group(self):
        group = str(uuid4())
        self.assertEqual(self.run_capture("no recall\n", synthetic_error_group=group,
                                         synthetic_error_category="fixture")["status"], "PENDING")
        self.assertEqual(self.native.proposals, [])
        self.assertEqual(self.run_capture("wrong form\n", synthetic_error_category="fixture")["status"], "PENDING")
        self.assertEqual(self.native.proposals, [])

    def test_approved_policy_error_keeps_verified_form_and_explicit_group(self):
        group = str(uuid4())
        result = self.run_capture("wrong form\n", error_group=group, error_category="word-form")
        self.assertEqual(result["status"], "VALIDATED")
        event = self.native.proposals[-1]["event"]
        self.assertEqual(event["policy_version"], "learning-policy-v1")
        self.assertEqual(event["payload"]["signature_version"], "explicit-group-v1")
        self.assertEqual(event["payload"]["error_signature"], group)
        self.assertEqual(event["payload"]["original_answer"], "wrong form")
        self.assertEqual(event["payload"]["verified_correction"], "correct form")
        self.assertNotIn("verified_cause", event["payload"])
        self.assertEqual(self.run_capture("wrong form\n", error_group=group, error_category="word-form",
                                          synthetic_error_group=group, synthetic_error_category="fixture")["status"], "PENDING")

    def test_invalid_revision(self):
        self.assertEqual(capture_recall(self.native, io.StringIO("x\n"), self.writer,
                                       catalog=self.catalog, introduction=self.intro, revision=True)["status"], "PENDING")
        self.assertEqual(self.native.calls, [])


if __name__ == "__main__":
    unittest.main()
