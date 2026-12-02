import json
import unittest
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
from study_catalog import StudyCatalog
from study_save import build_records, recover_registered, verified_engine
from types import SimpleNamespace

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

class RecoveryTests(unittest.TestCase):
    def fixture(self, mismatch=False, partial=False, drift=False):
        session, mid, eid, batch = [str(uuid4()) for _ in range(4)]
        receipt = {"event_id": eid, "batch_id": batch, "committed_revision": 19,
                   "commit_sequence": 19, "payload_hash": "a"*64,
                   "policy_version": "learning-policy-v1"}
        calls = []
        def request(op, body):
            calls.append(op)
            if op == "list":
                return {"status": "OK", "owner_revision": 19, "session_id": session,
                        "incomplete": False, "manifests": [{"manifest_id": mid,
                        "manifest_digest": "b"*64, "registered_at": "2026-12-02T05:00:00Z", "mode": "manual"}]}
            self.assertEqual(op, "read")
            self.assertEqual(body, {"session_id": session, "manifest_id": mid, "manifest_digest": "b"*64})
            return {"session_id": session, "owner_revision": 19, "mode": "manual",
                    "status": "PENDING", "code": "NEXT_CHUNK_REQUIRED" if partial else "OBSERVATIONS_VERIFIED",
                    "fully_saved": not partial, "total_chunks": 1, "committed_chunks": 0 if partial else 1,
                    "pending_event_ids": [eid] if partial else [], "receipts": [] if partial else [[receipt]]}
        class Reader:
            def first(self, query):
                return SimpleNamespace(data={"revision": 20 if drift else 19, "timezone": "Asia/Ho_Chi_Minh",
                    "records": [receipt | {"status": "COMMITTED",
                       "payload_hash": "c"*64 if mismatch else receipt["payload_hash"]}]})
        return recover_registered(request, Reader(), session, 19), calls

    def test_recovery_uses_verified_receipts_only(self):
        result, calls = self.fixture()
        self.assertEqual(calls, ["list", "read"])
        self.assertEqual(result["save_state"], "SAVE_VERIFIED")
        self.assertFalse(result["write_performed"])
        self.assertEqual(result["latest_save"]["engine_raw_status"], "PENDING")
        self.assertEqual(result["latest_save"]["committed_revision"], 19)

    def test_mismatch_and_revision_drift_fail_closed(self):
        for options in ({"mismatch": True}, {"drift": True}):
            result, calls = self.fixture(**options)
            self.assertEqual(result["save_state"], "UNCERTAIN")
            self.assertEqual(result["receipts"], {})
            self.assertEqual(calls, ["list", "read"])

    def test_pending_never_retries(self):
        result, calls = self.fixture(partial=True)
        self.assertEqual(result["save_state"], "PENDING")
        self.assertEqual(calls, ["list", "read"])

    def test_effective_status_preserves_raw(self):
        self.assertEqual(verified_engine({"status": "PENDING"}), {"status": "PENDING"})
        result = verified_engine({"status": "SAVE_VERIFIED", "engine_status": "PENDING"})
        self.assertEqual(result["engine_raw_status"], "PENDING")
        self.assertEqual(result["engine_status"], "OBSERVATIONS_VERIFIED")

if __name__ == "__main__":
    unittest.main()
