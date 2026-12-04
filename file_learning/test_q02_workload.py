"""Executable Q02 workload acceptance using synthetic state and existing index reader."""
import unittest
from uuid import UUID
from file_learning.test_records import observation
from file_learning.workload import workload, ReviewRound, retest, session_workload, unmet_goal, tutor_read_plan
from file_learning.indexes import Builder, Reader
from file_learning.test_indexes import item

PIN="a"*40
SESSION=observation()["session_id"]

def review_attempt(key, number):
    row=observation(knowledge_id=key[1])
    return {**row,"observation_id":str(UUID(int=10000+number)),
            "observed_at":"2026-12-04T12:00:00Z","local_date":"2026-12-04"}

CANDIDATES=[(f"v{i}","vocabulary",2) for i in range(12)]+[(f"c{i}","collocation",3) for i in range(12)]
class WorkloadTests(unittest.TestCase):
    def test_BR095_BR096_adaptive_quantity(self):
        def choose(n): return workload(available_minutes=n,due_remaining=0,complete=True,candidates=CANDIDATES,choice="new")
        self.assertEqual(choose(10)["counts"],{"vocabulary":5,"collocation":0})
        self.assertEqual(choose(36)["counts"],{"vocabulary":12,"collocation":4})
        self.assertEqual(choose(60)["counts"],{"vocabulary":12,"collocation":12})
        self.assertIsNone(workload(available_minutes=15,choice="new",candidates=CANDIDATES)["counts"])

    def test_BR097_no_review_cap_and_actual_completion(self):
        rows=[item(f"review-{i:03}",due="2026-12-01") for i in range(123)]
        builder=Builder()
        roots=builder.build({(r["domain"],r["knowledge_id"]):r for r in rows})
        reader=Reader(lambda path,ref:builder.files[path],commit=PIN,directories=roots)
        round=ReviewRound(reader,"2026-12-04",session_id=SESSION,page_size=17)
        first=round.next_page()
        self.assertEqual(round.remaining(),123)
        with self.assertRaises(ValueError): round.observed_completion(("lexical","not-seen"),review_attempt(first[0],0))
        with self.assertRaises(ValueError): round.observed_completion(first[0],review_attempt(first[1],0))
        with self.assertRaises(ValueError): round.observed_completion(first[0],{**review_attempt(first[0],0),"session_id":str(UUID(int=99))})
        for i,key in enumerate(first): round.observed_completion(key,review_attempt(key,i))
        with self.assertRaises(ValueError): round.observed_completion(first[0],review_attempt(first[0],0))
        self.assertEqual(round.remaining(),106)
        while not round.exhausted:
            for key in round.next_page(): round.observed_completion(key,review_attempt(key,len(round.completed)))
        self.assertEqual(len(round.seen),123)
        self.assertEqual(round.remaining(),0)
        self.assertEqual(round.next_page(),())
        self.assertEqual(workload(available_minutes=12,due_remaining=round.remaining(),complete=round.complete)["choices"],("new","early_review"))
        incomplete=ReviewRound(reader,"2026-12-04",session_id=SESSION,coverage="partial")
        incomplete.next_page()
        self.assertIsNone(incomplete.remaining())

    def test_BR098_high_backlog_is_advisory(self):
        base=dict(available_minutes=15,review_minutes=40,due_remaining=30,complete=True,candidates=CANDIDATES)
        r=workload(**base)
        self.assertTrue(r["high_backlog"])
        self.assertEqual(r["recommendation"],"FOCUS_DUE_AND_WEAKNESSES")
        self.assertIsNone(r["learner_choice"])
        self.assertEqual(workload(**base,choice="new",new_minutes=6)["counts"]["vocabulary"],3)
        self.assertFalse(workload(**base,choice="new",new_minutes=6)["writes"])

    def test_BR099_curriculum_and_bounded_personal_reads(self):
        route=tutor_read_plan("LEARN_VOCABULARY")
        self.assertEqual(len(route["route"]["state"]),5)
        self.assertFalse(route["read_ranked"])
        self.assertIn("knowledge/vocabulary/topics/education_and_learning.json",route["route"]["learning"])
        self.assertFalse(tutor_read_plan("LEARN_VOCABULARY",active_session=True)["route"]["state"])
        self.assertFalse(tutor_read_plan("GET_STUDY_PLAN",tracked=False)["route"]["state"])
        self.assertTrue(tutor_read_plan("LEARN_VOCABULARY",personalized=True)["read_ranked"])
        self.assertTrue(tutor_read_plan("REVIEW_DUE",active_session=True)["read_ranked"])

    def test_BR100_low_recall_and_unknown(self):
        base=dict(available_minutes=30,due_remaining=3,complete=True,recall_target=.7)
        low=workload(**base,recent_recall=(1,5))
        self.assertTrue(low["low_recall"])
        self.assertEqual(low["recommendation"],"FOCUS_DUE_AND_WEAKNESSES")
        self.assertFalse(workload(**base,recent_recall=(4,5))["low_recall"])
        self.assertIsNone(workload(**base,recent_recall=(0,0))["low_recall"])
        self.assertIsNone(workload(available_minutes=30)["high_backlog"])

    def test_BR101_due_done_learner_choice(self):
        base=dict(available_minutes=30,due_remaining=0,complete=True,candidates=CANDIDATES)
        r=workload(**base)
        self.assertEqual(r["choices"],("new","early_review"))
        self.assertIsNone(r["new_items"])
        self.assertIsNone(workload(**base,choice="early_review")["new_items"])
        self.assertTrue(workload(**base,choice="new")["new_items"])
        self.assertFalse(workload(available_minutes=30,due_remaining=0,complete=False)["due_complete"])

    def test_BR102_short_session(self):
        for n in (10,12,15):
            r=workload(available_minutes=n,due_remaining=8,complete=True,review_minutes=15)
            self.assertIn("SHORT_SESSION",r["reasons"])
            self.assertEqual(r["priority"],"ranked_due_first")
            self.assertEqual(r["recommendation"],"FOCUS_DUE_AND_WEAKNESSES")
        self.assertNotIn("SHORT_SESSION",workload(available_minutes=16)["reasons"])

    def test_BR103_repeat_forgetting(self):
        h=[("failed","form_recall","old1"),("failed","form_recall","old2")]
        r=retest(h,context_id="new3")
        self.assertNotEqual(r["form"],"form_recall")
        self.assertTrue(r["diagnose"] and r["contrast"])
        self.assertIsNone(r["assessment"])
        with self.assertRaises(ValueError): retest(h,context_id="old2")
        self.assertIsNone(retest(h[:1],context_id="new3"))

    def test_BR104_unmet_no_quota_carry(self):
        r=unmet_goal(9,4)
        self.assertEqual((r["unmet"],r["carry_forward_quota"],r["saved"]),(5,0,False))
        self.assertIn("unmet: 5",r["checkpoint_note"])
        self.assertEqual(workload(available_minutes=10,due_remaining=0,complete=True,choice="new",
                                  candidates=CANDIDATES)["counts"]["vocabulary"],5)

    def test_BR105_workload_scope(self):
        self.assertEqual(session_workload(40,requested_minutes=12)["default_minutes"],40)
        self.assertIsNone(session_workload(40,requested_minutes=12)["proposed_default_minutes"])
        r=session_workload(40,requested_minutes=25,change_default=True)
        self.assertEqual(r["proposed_default_minutes"],25)
        self.assertFalse(r["persisted"])
        self.assertEqual(session_workload(40)["session_minutes"],40)
        with self.assertRaises(ValueError): session_workload(40,change_default=True)
