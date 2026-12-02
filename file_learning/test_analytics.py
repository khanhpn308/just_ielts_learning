import json
import unittest

from file_learning.analytics import (
    aggregate,
    current,
    lexical_rates,
    partition,
    period_bounds,
)
from file_learning.srs import blank
from file_learning.test_srs import VECTORS


class AnalyticsTests(unittest.TestCase):
    def test_frozen_analytics_vectors(self):
        for case in json.loads(VECTORS.read_bytes())["cases"]:
            if case["id"] not in ("A01", "A02"):
                continue
            rate = lexical_rates(case["input"])["independent_recall"]
            if case["id"] == "A01":
                self.assertEqual({k: rate[k] for k in case["expected"]}, case["expected"])
            else:
                self.assertIsNone(rate["rate"])

    def test_periods_and_distinct_unions(self):
        self.assertEqual(period_bounds("2024-02-29", "weekly"), ("2024-02-26", "2024-03-04"))
        self.assertEqual(period_bounds("2024-02-29", "monthly"), ("2024-02-01", "2024-03-01"))
        sample = {"session_id": "s", "knowledge_id": "k", "domain": "lexical",
                  "kind": "lexical_assessment", "outcome": "recalled", "knowledge_kind": "vocabulary"}
        rows = [{**sample, "date": day} for day in ("2024-02-29", "2024-03-01", "2024-03-01")]
        rows += [{"date": "2024-03-01", "domain": "lexical", "knowledge_id": "k",
                  "session_id": None, "kind": "decay"}]
        split = {**partition(rows[:1]), **partition(rows[1:])}
        self.assertEqual(aggregate(split), aggregate(partition(rows)))
        result = aggregate(split, coverage="partial")
        self.assertEqual(result["coverage"], "partial")
        self.assertEqual((result["assessed_unique"], result["reviewed_item_days"]), (1, 2))
        self.assertEqual(result["lexical_rates"]["independent_recall"]["denominator"], 3)
        self.assertEqual((result["assessment_lapses"], result["decay_lapses"]), (0, 1))
        self.assertIsNone(result["study_duration_minutes"])

    def test_as_of_due_and_defer(self):
        due = {**blank("lexical", "l"), "due": "2024-01-01"}
        states = {("lexical", "l"): due,
                  ("lexical", "m"): {**due, "knowledge_id": "m", "defer_until": "2024-03-01"}}
        lexical = current(states, as_of="2024-02-29")["domains"]["lexical"]
        self.assertEqual((lexical["overdue"], lexical["deferred"]), (1, 1))
