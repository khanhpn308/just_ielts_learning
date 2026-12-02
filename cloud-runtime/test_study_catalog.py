"""Offline qualification only; never write learner events."""
import os
import unittest
from pathlib import Path
from study_catalog import StudyCatalog
from pinned_catalog import create_catalog, CatalogDenied

ROOT = Path(os.environ.get("IELTS_TEST_CATALOG_ROOT", "/app/cloud-catalog"))

class StudyCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = StudyCatalog(ROOT)

    def test_inventory(self):
        records = self.catalog.inventory()
        self.assertEqual(len(records), 38)
        self.assertEqual(sum(r["introduction"] is not None for r in records), 29)
        self.assertEqual(sum(r["pending_reason"] == "SOURCE_VERIFICATION_PENDING" for r in records), 6)
        self.assertEqual(sum(r["pending_reason"] == "CROSS_KIND_IDENTITY_CONFLICT" for r in records), 3)

    def test_collocations_have_distinct_reviewed_keys(self):
        records = self.catalog.inventory()
        eligible = [r for r in records if r["introduction"]]
        self.assertEqual(len({r["introduction"]["entry_key"] for r in eligible}), 29)
        self.assertEqual(sum(r["introduction"]["kind"] == "collocation" for r in eligible), 9)
        conflict = self.catalog.resolve("COL-AUTH-EDU-003")
        self.assertIsNone(conflict["introduction"])
        self.assertEqual(conflict["identity_conflict_with"], "VOC-AUTH-EDU-008")

    def test_existing_pilot_identity_unchanged(self):
        pilot = create_catalog(ROOT)
        record = self.catalog.resolve("VOC-AUTH-EDU-001")
        self.assertEqual(record["source"], pilot.source)
        self.assertEqual(record["introduction"], pilot.introduction)

    def test_unknown_and_copy(self):
        with self.assertRaises(CatalogDenied):
            self.catalog.resolve("../secret")
        record = self.catalog.resolve("VOC-AUTH-EDU-002")
        record["introduction"]["entry_key"] = "changed"
        self.assertNotEqual(record, self.catalog.resolve("VOC-AUTH-EDU-002"))

if __name__ == "__main__":
    unittest.main()
