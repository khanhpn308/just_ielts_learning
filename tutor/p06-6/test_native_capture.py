import io
import json
import unittest
from uuid import uuid4

from native_capture import capture_encounter


class Native:
    def __init__(self):
        self.exercise = str(uuid4())
        self.calls = []
        self.item = {"expression": "synthetic", "meaning_vi": "synthetic meaning"}
        self.failure = False
        self.bad_binding = False

    def action(self, action, kind, **kwargs):
        self.calls.append((action, kind, kwargs))
        if kind == "present":
            return {"status": "TEACHING_PRESENTED", "exercise_id": self.exercise, "item": self.item}
        if self.failure:
            return {"status": "PENDING", "code": "CAPTURE_NOT_DURABLE"}
        return {"status": "OBSERVED", "observation": {
            "observation_id": action, "exercise_id": str(uuid4()) if self.bad_binding else self.exercise,
            "action": kind, "mode": "teaching",
        }}


class CaptureTests(unittest.TestCase):
    def setUp(self):
        self.native = Native()
        self.intro = str(uuid4())
        self.writer = io.StringIO()

    def capture(self, answer):
        return capture_encounter(self.native, io.StringIO(answer), self.writer,
                                 introduction=self.intro)

    def test_exact_display_precedes_acknowledgement(self):
        case = self
        class Reader:
            def readline(self, size):
                case.assertEqual(size, 16)
                case.assertEqual(json.loads(case.writer.getvalue().split("\nType ")[0]), case.native.item)
                case.assertEqual([c[1] for c in case.native.calls], ["present"])
                return "SEEN\n"
        result = capture_encounter(self.native, Reader(), self.writer, introduction=self.intro)
        self.assertEqual(result["status"], "OBSERVED")
        self.assertEqual(self.native.calls[1][2], {"exercise_id": self.native.exercise,
                                                  "introduction": self.intro})
        self.assertNotEqual(self.native.calls[0][0], self.native.calls[1][0])

    def test_decline_eof_partial_and_unexpected_input(self):
        for answer in ("DECLINE\n", "", "SEEN", "seen\n", "SEEN extra\n"):
            with self.subTest(answer=answer):
                self.native.calls.clear()
                self.assertEqual(self.capture(answer)["status"], "REJECTED")
                self.assertEqual([c[1] for c in self.native.calls], ["present"])

    def test_invalid_introduction_never_presents(self):
        self.intro = "bad"
        self.assertEqual(self.capture("SEEN\n")["status"], "PENDING")
        self.assertEqual(self.native.calls, [])

    def test_display_failure_never_captures(self):
        self.writer.close()
        self.assertEqual(self.capture("SEEN\n")["status"], "PENDING")
        self.assertEqual([c[1] for c in self.native.calls], ["present"])

    def test_short_write_never_captures(self):
        class Short:
            def write(self, text):
                return len(text) - 1
        self.writer = Short()
        self.assertEqual(self.capture("SEEN\n")["status"], "PENDING")
        self.assertEqual([c[1] for c in self.native.calls], ["present"])

    def test_unexpected_item_fields_not_displayed(self):
        self.native.item["answer_key"] = "private"
        self.assertEqual(self.capture("SEEN\n")["status"], "PENDING")
        self.assertEqual(self.writer.getvalue(), "")
        self.assertEqual(len(self.native.calls), 1)

    def test_failed_durable_capture_not_reported_observed(self):
        self.native.failure = True
        self.assertEqual(self.capture("SEEN\n")["status"], "PENDING")

    def test_mismatched_capture_not_reported_observed(self):
        self.native.bad_binding = True
        self.assertEqual(self.capture("SEEN\n")["status"], "PENDING")


if __name__ == "__main__":
    unittest.main()
