"""Synthetic multi-event fixtures; no production data, writes or attestations."""
import unittest
from pathlib import Path
from uuid import UUID, uuid5
from copy import deepcopy
from study_catalog import StudyCatalog
from study_save_plan import prepare_review, verify_manifest, StudyPlanDenied

def ident(text):
    return str(uuid5(UUID("00000000-0000-0000-0000-000000000001"), text))

class StudyPlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = StudyCatalog(Path("/app/cloud-catalog"))

    def fixture(self):
        session = ident("session")
        scope = {"owner_id": ident("owner"), "installation_id": ident("install"), "resource": "urn:test"}
        clock = {"observed_at": "2026-01-01T00:00:00Z", "local_date": "2026-01-01",
                 "timezone": "UTC", "utc_offset_seconds": 0}
        rows = []
        for i, record in enumerate(r for r in self.catalog.inventory() if r["introduction"] is not None):
            if i == 10:
                break
            event = {"event_id": ident("event" + str(i)), "event_type": "ITEM_INTRODUCED",
                     "contract_version": 1, "policy_version": "learning-policy-v1",
                     "session_id": session, "source": record["source"], "expected_revision": 3 + i,
                     "payload": record["introduction"], **clock}
            rows.append({"event": event, "reference": {"id": ident("attestation" + str(i))},
                         "capture_order": i, "committed": False, "introduction": None,
                         "last_item_observed_at": None, "introduction_committed": False})
        snapshot = {"checkpoint": {"status": "active", "revision": 1}, "owner_revision": 3,
                    "last_observed_at": None, "incomplete": False, "observations": rows,
                    "consent_version": 1}
        return scope, session, snapshot, {"id": ident("action"), "kind": "manual", **clock}

    def test_ten_event_review_is_frozen(self):
        scope, session, snapshot, action = self.fixture()
        result = prepare_review(scope, session, snapshot, action)
        self.assertEqual(result["status"], "PREVIEW_ONLY")
        self.assertEqual(result["expected_final_revision"], 13)
        self.assertEqual(len(result["required_event_ids"]), 10)
        self.assertFalse(result["write_authorized"])
        self.assertEqual(result["manifest_digest"], prepare_review(scope, session, snapshot, action)["manifest_digest"])
        snapshot["observations"][0]["event"]["payload"]["meaning_vi"] = "changed"
        self.assertNotEqual(result["manifest_digest"], prepare_review(scope, session, snapshot, action)["manifest_digest"])

    def test_duplicate_and_pending_fail_closed(self):
        scope, session, snapshot, action = self.fixture()
        report = prepare_review(scope, session, snapshot, action, pending=[{"id": ident("missing"), "reason": "UNVERIFIED", "required": True}])
        self.assertIsNone(report["manifest"])
        self.assertFalse(report["write_authorized"])
        snapshot["observations"].append(deepcopy(snapshot["observations"][0]))
        with self.assertRaises(StudyPlanDenied):
            prepare_review(scope, session, snapshot, action)

    def test_tamper_and_owner_denied(self):
        scope, session, snapshot, action = self.fixture()
        manifest = prepare_review(scope, session, snapshot, action)["manifest"]
        with self.assertRaises(StudyPlanDenied):
            verify_manifest(manifest, scope | {"owner_id": ident("other")}, session, 3)
        manifest["batches"][0]["document"]["events"][0]["payload"]["meaning_vi"] = "changed"
        with self.assertRaises(StudyPlanDenied):
            verify_manifest(manifest, scope, session, 3)

if __name__ == "__main__":
    unittest.main()
