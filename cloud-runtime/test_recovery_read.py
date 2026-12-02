"""Offline adapter routing and snapshot checks; no hosted credentials."""
import importlib.util
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
import unittest

from retrieval import ReadFailure

spec = importlib.util.spec_from_file_location("recovery_read", Path(__file__).with_name("recovery-read.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

NOW = datetime(2026, 12, 1, 20, tzinfo=timezone.utc)

class Fixture:
    def __init__(self, drift=False):
        self.calls = []
        self.drift = drift

    def first(self, query):
        self.calls.append(query)
        data = {"timezone": "Asia/Ho_Chi_Minh",
                "revision": 3 if not self.drift or query.operation == "get_my_profile" else 4,
                "records": [{"target_band": 7.5}] if query.operation == "get_my_profile" else [],
                "has_more": False, "total_matching": 0}
        return SimpleNamespace(data=data)

class ReadTests(unittest.TestCase):
    def test_history_reads_vocab_and_collocations_without_mutation(self):
        fixture = Fixture()
        result = module.dispatch(fixture, "get_learning_history", NOW)
        self.assertEqual(result["revision"], 3)
        self.assertFalse(result["write_performed"])
        self.assertEqual(set(result["sections"]), {"sessions", "vocabulary", "collocations"})
        self.assertEqual([q.operation for q in fixture.calls],
                         ["get_my_profile", "get_my_sessions", "list_studied_items", "list_studied_items"])
        self.assertEqual(dict(fixture.calls[-1].filters), {"kind": "collocation"})
        self.assertIn("BOUNDED_FIRST_PAGE", result["limitations"])

    def test_due_uses_learner_date(self):
        fixture = Fixture()
        module.dispatch(fixture, "get_due_reviews", NOW)
        self.assertEqual(dict(fixture.calls[-1].filters), {"as_of": "2026-12-02"})

    def test_reject_mixed_revision_and_unknown_operation(self):
        with self.assertRaises(ReadFailure):
            module.dispatch(Fixture(drift=True), "get_error_log", NOW)
        fixture = Fixture()
        with self.assertRaises(ValueError):
            module.dispatch(fixture, "write", NOW)
        self.assertEqual(fixture.calls, [])

if __name__ == "__main__":
    unittest.main()
