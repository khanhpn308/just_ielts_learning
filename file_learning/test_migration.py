import unittest

from file_learning.migration import historical_baseline
from file_learning.records import canonical
from file_learning.srs import assess_lexical
from file_learning.test_srs import event, prior


def legacy_export():
    return {
        "format": "ielts-legacy-export-v1", "export_id": "fixture", "historical_policy": "learning-policy-v1",
        "coverage": "partial",
        "items": [{"kind": "vocabulary", "expression": "allocate", "pos": "verb", "sense": "assign",
                   "entry_key": "allocate|verb|assign", "historical_id": "historical-001",
                   "level": 2, "stage": 3, "due": "2026-12-09", "introduced_date": None,
                   "source_refs": [{"path": "knowledge/vocabulary/topics/academic_language.json", "ref": "legacy"}]}],
        "events": [{"event_id": "legacy-event-1", "sequence": 4, "historical_id": "historical-001",
                    "checked_local_date": None, "policy_version": "learning-policy-v1",
                    "evidence": {"answer": "To assign resources."}, "source_refs": []}],
        "receipts": [{"receipt_id": "legacy-receipt", "policy_version": "learning-policy-v1",
                      "committed_event_ids": ["legacy-event-1", "legacy-event-missing"]}],
    }


class MigrationTests(unittest.TestCase):
    def test_preserves_baseline_and_new_early_review_differs_intentionally(self):
        source = legacy_export()
        migrated = historical_baseline(canonical(source))
        for key in ("items", "events", "receipts", "coverage", "historical_policy"):
            self.assertEqual(migrated[key], source[key])
        item = migrated["items"][0]
        self.assertIsNone(item["introduced_date"])
        state = prior("lexical", knowledge_id=item["historical_id"], level=item["level"],
                      stage=item["stage"], due=item["due"])
        new = assess_lexical(state, event("recalled", "2026-12-04"))
        self.assertEqual((state["stage"], state["due"]), (3, "2026-12-09"))
        self.assertEqual((new["stage"], new["due"]), (4, "2026-12-20"))

    def test_complete_claim_requires_all_receipt_members_and_preserves_ids(self):
        source = legacy_export()
        with self.assertRaisesRegex(ValueError, "MISSING_HISTORICAL_RECEIPT_EVENT"):
            historical_baseline(canonical(source | {"coverage": "complete"}))
        source["items"] *= 2
        with self.assertRaisesRegex(ValueError, "DUPLICATE_HISTORICAL_IDENTITY"):
            historical_baseline(canonical(source))
