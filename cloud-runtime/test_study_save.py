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

class ExerciseCandidateTests(unittest.TestCase):
    def test_exact_grading_and_unqualified_error_are_separate(self):
        from pinned_catalog import create_catalog
        from study_save import build_assessment
        cat = create_catalog("/app/cloud-catalog")
        scope = {k:str(uuid4()) for k in ("installation_id","owner_id","auth_session_id")}
        exercise, review, intro = str(uuid4()), str(uuid4()), {"event_id":str(uuid4())}
        snap, now = {"owner_revision":19}, datetime.now(timezone.utc)
        def build(answer, mode="independent"):
            return build_assessment(cat,answer,mode,review,exercise,scope,snap,intro,now)
        correct=build(cat.expression)
        self.assertEqual(correct["record"]["event"]["payload"]["outcome"],"recalled")
        self.assertEqual(correct["record"]["event"]["expected_revision"],19)
        self.assertEqual(correct,build(cat.expression))
        self.assertEqual(build(cat.expression,"assisted")["record"]["event"]["payload"]["outcome"],"assisted")
        self.assertEqual(build("không nhớ")["record"]["event"]["payload"]["outcome"],"failed")
        wrong=build("cramming")
        self.assertEqual(wrong["status"],"QUALIFIED")
        self.assertEqual([r["event"]["event_type"] for r in wrong["records"]],["ITEM_ASSESSED","ERROR_OBSERVED"])
        self.assertEqual([r["event"]["expected_revision"] for r in wrong["records"]],[19,20])
        self.assertEqual(wrong["records"][0]["event"]["payload"]["outcome"],"failed")
        self.assertEqual(wrong["records"][1]["event"]["payload"]["verified_correction"],cat.expression)
        self.assertFalse(wrong["records"][1]["eligible"])
        self.assertEqual(wrong,build("cramming"))
        self.assertEqual(len(build("không nhớ")["records"]),1)
        self.assertEqual(build("unknown arbitrary answer")["code"],"STUDY_RESPONSE_NOT_QUALIFIED")
        with self.assertRaises(ValueError):
            build(" ")
        with self.assertRaises(ValueError):
            build(cat.expression,"productive")


    def test_verified_error_freezes_single_atomic_batch(self):
        from unittest.mock import patch
        from pinned_catalog import create_catalog
        from study_save import build_assessment, freeze_preview
        from study_save_plan import verify_manifest
        from planning import digest
        cat = create_catalog("/app/cloud-catalog")
        scope = {k:str(uuid4()) for k in ("installation_id","owner_id","auth_session_id")}
        scope["resource"] = "urn:test"
        exercise, review, intro = str(uuid4()), str(uuid4()), {"event_id":str(uuid4())}
        now = datetime(2026, 1, 3, 12, tzinfo=timezone.utc)
        snap = {"owner_revision":20,"observations":[],"checkpoint":{"status":"active","revision":1},
                "last_observed_at":None,"incomplete":False,"consent_version":1}
        candidate = build_assessment(cat,"cramming","independent",review,exercise,scope,snap,intro,now)
        records = candidate["records"]
        refs = [{"id":r["observation"]["observation_id"],"event_digest":digest(r["event"]),
                 "evidence_digest":digest(r)} for r in records]
        # No hosted credentials, writes or real learner observations in this test.
        with patch("study_save.proof", return_value=refs) as proof:
            preview = freeze_preview(review,scope,snap,records,candidate["items"],now,object())
            proof.assert_called_once()
            self.assertIs(proof.call_args.args[-1],False)
        manifest = preview["draft"]["manifest"]
        self.assertEqual(preview["expected_final_revision"],22)
        self.assertEqual(len(manifest["batches"]),1)
        self.assertEqual(manifest["batches"][0]["document"]["events"],[r["event"] for r in records])
        self.assertEqual(manifest["required_event_ids"],verify_manifest(manifest,scope,manifest["session_id"],20))
        self.assertEqual([x["depends_on"] for x in manifest["evidence"]],[intro["event_id"]]*2)
        self.assertEqual(manifest["consent_basis"],"explicit")
        # A stale second event must invalidate the complete preview.
        records[1]["event"]["expected_revision"]=23
        with patch("study_save.proof", return_value=refs):
            with self.assertRaises(ValueError):
                freeze_preview(review,scope,snap,records,candidate["items"],now,object())

if __name__ == "__main__":
    unittest.main()
