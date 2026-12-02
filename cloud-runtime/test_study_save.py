import json
import unittest
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
from study_catalog import StudyCatalog
from study_save import build_records

class ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = StudyCatalog("/app/cloud-catalog")

    def test_registry_parity(self):
        expected = [{k:r[k] for k in ("item_id","source","introduction")}
                    for r in self.catalog.inventory() if r["introduction"] is not None]
        actual = json.loads(Path(__file__).with_name("study_source_registry.json").read_text())
        self.assertEqual(expected, actual)
        self.assertEqual(len(actual), 29)

    def test_batch_and_stable_ids(self):
        vocab = [r for r in self.catalog.inventory() if r["kind"] == "vocabulary" and r["introduction"]][:10]
        col = [r for r in self.catalog.inventory() if r["kind"] == "collocation" and r["introduction"]][:5]
        ids = [r["item_id"] for r in vocab+col]
        snap = {"owner_revision":3,"observations":[]}
        scope = {k:str(uuid4()) for k in ("installation_id","owner_id","auth_session_id")}
        review = str(uuid4())
        now = datetime.now(timezone.utc)
        records, items = build_records(self.catalog, ids, snap, scope, review, now)
        self.assertEqual(len(records), 15)
        self.assertEqual([r["event"]["expected_revision"] for r in records], list(range(3,18)))
        self.assertEqual(records, build_records(self.catalog, ids, snap, scope, review, now)[0])
        self.assertEqual(sum(i["kind"] == "collocation" for i in items),5)
        with self.assertRaises(ValueError):
            build_records(self.catalog, ids+[ids[0]], snap, scope, review, now)

if __name__ == "__main__":
    unittest.main()
