"""Synthetic persisted fixtures; independent Tutor instances, no writes."""
import sys
import unittest
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p06-2"))
from retrieval import Reader
from session_recovery import Recovery, OPERATIONS

NOW = datetime(2026, 12, 1, 20, tzinfo=timezone.utc)
DAY = "2026-12-02"
ZONE = "Asia/Ho_Chi_Minh"
SID = "12345678-1234-4234-8234-123456789abc"
KEY = "sample|noun|one"
NEW = "other|noun|one"
EVENT = "12345678-1234-4234-8234-123456789abd"


ACTIVITY_COUNTS = {"introductions":0,"encounters":0,"assessments":0,"error_occurrences":0,"practice_attempts":0}


class Fixture:
    def __init__(self):
        self.revision = 4
        self.session = "paused"
        self.learned = True
        self.calls = []
        self.fail = set()
        self.drift = False
        self.receipt = False

    def __call__(self, op, args):
        self.calls.append((op, deepcopy(args)))
        if op in self.fail:
            raise RuntimeError("private transport error")
        f = dict(args.get("filters", {}))
        records, meta = [], {}
        limit, budget = {"get_my_profile": (1, 16384), "get_item_state": (20, 65536),
                         "get_session_summary": (1, 32768), "get_event_receipt": (1, 16384)
                         }.get(op, (args.get("limit", 50), 65536))
        rev = self.revision + (1 if self.drift and op != "get_my_profile" else 0)
        item = dict(expression="sample", pos="noun", sense_key="one", kind="vocabulary",
                    normalization_version="lexical-nfkc-casefold-u15-v1",
                    first_studied_date="2026-11-30", first_session_id=SID)
        srs = dict(level=2, review_stage=0, last_outcome="recalled",
                   last_review_date="2026-11-30", next_review_date=DAY, review_count=1,
                   lapse_count=0, last_advanced_date=None,
                   policy_version="learning-policy-v1", revision=self.revision,
                   supported_schedule=True)
        session = dict(session_id=SID, opened_at=None, closed_at=None,
                       local_date="2026-11-30", timezone=ZONE, skill="vocabulary",
                       activity_type="study", source_ref_id=None, track_id=None, unit_key=None,
                       status=self.session, current_item=KEY if self.session != "closed" else None,
                       next_action="Recall" if self.session != "closed" else None,
                       duration_seconds=None, revision=self.revision)
        if op == "get_my_profile":
            records = [dict(timezone=ZONE, target_band=7.5, active_track=None, revision=rev)]
        elif op == "get_progress_summary":
            f["current_as_of"] = DAY
            n = int(self.learned)
            counts = dict(completed=0, partial=0, no_evidence=0)
            meta = dict(current_state=dict(valid_on=DAY, scheduled_items=n, due=n, overdue=0,
                        unknown_due=0, unknown_mastery=0, unknown_stage=0,
                        unsupported_schedule_rows=0, mastery=[0,0,n,0], stages=[n,0,0,0,0,0],
                        units=counts, topics=counts), retention=None, verified_practice_accuracy=None,
                        limitations=["RETENTION_DEFINITION_PENDING","VERIFIED_GRADING_UNAVAILABLE",
                                     "SYNTHETIC_CURRICULUM_SCOPE"])
        elif op == "get_my_sessions":
            if self.session and (f["status"] == "all" or self.session != "closed"):
                records = [session]
        elif op == "get_session_summary":
            if self.session and f["session_id"] == SID:
                records = [session | dict(goal=None, attempted_scope=None, observed_outcomes=None,
                                          source=None, activity_counts=ACTIVITY_COUNTS)]
        elif op == "get_due_reviews":
            f.setdefault("overdue_only", False)
            meta = dict(due=int(self.learned), overdue=0)
            if self.learned:
                records = [{k:v for k,v in item.items() if k not in ("kind","first_studied_date")}
                           | {k:v for k,v in srs.items() if k != "supported_schedule"} | {"entry_key": KEY}]
        elif op == "get_recent_vocabulary":
            f["kind"] = "vocabulary"
            if self.learned:
                records = [{k:v for k,v in item.items() if k != "first_session_id"}
                           | dict(entry_key=KEY, session_id=SID, source_ref_id=None,
                                  event_id=None, membership_origin="unverified_legacy")]
        elif op == "get_item_state":
            for key in f["entry_keys"]:
                found = self.learned and key == KEY
                records.append(dict(entry_key=key, found=found,
                                    item=item if found else None, srs=srs if found else None))
        elif op == "get_event_receipt":
            if self.receipt:
                records = [dict(status="committed", event_id=f["event_id"], batch_id=SID,
                                committed_revision=4, commit_sequence=4, payload_hash="a"*64,
                                received_at="2026-12-01T00:00:00Z", policy_version="learning-policy-v1")]
        elif op != "get_open_errors":
            raise AssertionError("unexpected operation")
        return dict(version="selective-retrieval-v1", status="OK", operation=op,
                    revision=rev, filters=f, timezone=ZONE, sort="fixture", total_matching=len(records),
                    limit=limit, byte_budget=budget, meta=meta, has_more=False,
                    returned_count=len(records), next_cursor=None, records=records)


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()

    def restore(self, message, **kwargs):
        return Recovery(Reader(self.f), OPERATIONS).restore(message, now=NOW, **kwargs)

    def test_independent_instances_restore_same_persisted_evidence(self):
        before = self.restore("Tiếp tục học", candidate_keys=[KEY, NEW])
        after = self.restore("Tiếp tục học", candidate_keys=[KEY, NEW])
        self.assertEqual(before, after)
        self.assertEqual(after["status"], "OK")
        self.assertEqual(after["item_states"][KEY]["classification"], "PREVIOUSLY_STUDIED")
        self.assertEqual(after["item_states"][NEW]["classification"], "NOT_FOUND")
        self.assertEqual(after["checkpoint"]["session_id"], SID)
        self.assertEqual(after["next_action"], "RESUME_PAUSED_CHECKPOINT_WITH_AUTHORIZED_LIFECYCLE")
        self.assertTrue(all(op in OPERATIONS for op, _ in self.f.calls))

    def test_due_inclusive_and_explicit_intents(self):
        due = self.restore("Ôn tập từ vựng")
        self.assertEqual(due["local_date"], DAY)
        self.assertEqual(due["next_action"], "REVIEW_DUE_VOCABULARY")
        self.assertEqual(due["due_reviews"]["records"][0]["entry_key"], KEY)
        self.assertEqual(self.restore("Xem tiến độ")["next_action"], "SHOW_PROGRESS")
        self.assertEqual(self.restore("Sửa lỗi sai")["next_action"], "NO_OPEN_ERRORS")
        self.assertEqual(self.restore("Hôm nay học gì?")["next_action"],
                         "RESUME_PAUSED_CHECKPOINT_WITH_AUTHORIZED_LIFECYCLE")

    def test_completed_and_fresh(self):
        self.f.session = "closed"
        state = self.restore("Hôm nay học gì?")
        self.assertEqual(state["session_state"], "COMPLETED")
        self.assertEqual(state["next_action"], "REVIEW_DUE_VOCABULARY")
        self.f.session, self.f.revision, self.f.learned = None, 0, False
        state = self.restore("Tiếp tục học")
        self.assertEqual(state["learner_state"], "FRESH")
        self.assertEqual(state["next_action"], "RESOLVE_PINNED_CURRICULUM_AND_CHECK_ITEM_KEYS")

    def test_missing_is_unknown(self):
        self.f.fail.add("get_item_state")
        result = self.restore("Tiếp tục học", candidate_keys=[KEY])
        self.assertEqual(result["status"], "PARTIAL")
        self.assertEqual(result["item_states"][KEY]["classification"], "UNKNOWN")
        self.f.fail.add("get_my_profile")
        self.assertEqual(self.restore("Tiếp tục học")["status"], "UNAVAILABLE")

    def test_hosted_capabilities_only(self):
        result = Recovery(Reader(self.f), {"get_my_profile","get_progress_summary"}).restore(
            "Tiếp tục học", now=NOW)
        self.assertEqual(result["status"], "PARTIAL")
        self.assertEqual(result["next_action"], "RETRY_SESSION_DISCOVERY")
        self.assertIsNone(result["due_reviews"])
        self.assertEqual([op for op, _ in self.f.calls], ["get_my_profile","get_progress_summary"])

    def test_mixed_revision_discarded(self):
        self.f.drift = True
        result = self.restore("Tiếp tục học")
        self.assertEqual(result["reason"], "SNAPSHOT_CHANGED")
        self.assertNotIn("checkpoint", result)

    def test_receipt_absence_inconclusive(self):
        self.assertEqual(self.restore("Tiếp tục học", receipt_ids=[EVENT])["save_state"], "UNRESOLVED")
        self.f.receipt = True
        self.assertEqual(self.restore("Tiếp tục học", receipt_ids=[EVENT])["save_state"],
                         "REFERENCED_RECEIPTS_PRESENT")


if __name__ == "__main__":
    unittest.main()
