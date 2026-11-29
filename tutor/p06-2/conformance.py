"""Deterministic fixtures. Run with the pinned P06.1 Python dependencies."""
import json
import unittest
from dataclasses import replace
from pathlib import Path

from corpus import Corpus
from feedback import Slot, Stage, Submission, recall_prompt, transition
from retrieval import Page, Query, Reader, ReadFailure, contract
from routing import Context, Intent, SessionRef, classify, route_turn

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
A = "00000000-0000-4000-8000-000000000001"
B = "00000000-0000-4000-8000-000000000002"
CURSOR = "A." + "A" * 43


class Deterministic(unittest.TestCase):
    def setUp(self):
        self.corpus = Corpus(ROOT, "test-checkout", private_projection=True)
        self.calls = []

    def turn(self, text, backend=None, **options):
        return route_turn(text, Reader(backend), self.corpus, **options)

    def test_bilingual_fixtures_and_legacy_registry(self):
        fixtures = json.loads((HERE / "routing-fixtures.v1.json").read_text())
        for message, expected in fixtures:
            with self.subTest(message=message):
                self.assertEqual(classify(message).name, expected)
        canonical = self.corpus.load("indexes/request_router.json")["intents"]
        from routing import INTENTS

        self.assertLessEqual(canonical.keys(), INTENTS.keys())

    def test_semantic_proposal_with_explicit_priority(self):
        proposal = Intent("START_PRACTICE", {"skill": "writing", "part": "task-1"})
        self.assertEqual(self.turn("May I try a data description?", proposal=proposal)["status"], "AWAITING_RESPONSE")
        active = Context(active_task=proposal)
        self.assertEqual(self.turn("Xem lộ trình", context=active, proposal=proposal)["status"], "STATIC_CURRICULUM")
        self.assertEqual(self.turn("What should I study?", context=active)["status"], "AWAITING_RESPONSE")
        self.assertEqual(self.turn("What should I study?")["reason"], "CAPABILITY_UNAVAILABLE")
        unsupported = Intent("REVIEW_DUE_VOCABULARY", {"topic_id": "education_and_learning"})
        self.assertEqual(self.turn("What is on my review list?", proposal=unsupported)["reason"], "EXACT_SCOPE_UNAVAILABLE")

    def test_exact_corpus_and_missing_dependencies(self):
        unit = self.turn("Học IVU-60 Unit 1")
        self.assertEqual(unit["unit_key"], "IVU-60-U001")
        self.assertIn("AUDIO_MISSING", unit["limitations"])
        self.assertNotIn("answer_key", unit)
        self.assertEqual(self.turn("Học IVU-60 Unit 77")["status"], "EXACT_UNIT_UNAVAILABLE")
        self.assertEqual(self.turn("Học chủ đề Environment")["topic_id"], "environment_and_climate")
        self.assertEqual(self.turn("Reading VOL 6 Test 99 Passage 1")["status"], "EXACT_PRACTICE_UNAVAILABLE")
        self.assertEqual(self.turn("Reading VOL 6 Test 6")["status"], "EXACT_PASSAGE_REQUIRED")
        listening = self.turn("Listening VOL 9 Test 6 Part 2")
        self.assertEqual(listening["status"], "AUDIO_UNAVAILABLE")
        self.assertEqual(listening["section"], "2")
        self.assertTrue(listening["missing_audio"][0].endswith("TEST 6.mp4"))
        missing = Intent("START_PRACTICE", {"skill": "writing", "part": "task-2", "item_id": "MISSING"})
        self.assertEqual(self.turn("May I try the specific essay?", proposal=missing)["status"], "EXACT_PRACTICE_UNAVAILABLE")
        self.assertEqual(self.turn("Cách luyện Speaking")["status"], "EVIDENCE_READY")
        with self.assertRaises(ReadFailure):
            self.corpus.path("library/../../.learner/curriculum.json")

    def test_feedback_preparation_partial_scoped_and_evidence(self):
        prepared = self.turn("Reading VOL 6 Test 6 Passage 1")
        self.assertTrue(all("/feedback/" not in path for path in prepared["sources"]))
        exercise = prepared["exercise"]
        first, second = exercise.slots[:2]
        submission = Submission(exercise.source, {first.id: "B", second.id: " "}, "actual_user", True)
        result = self.turn("Here are my answers", exercise=exercise, submission=submission)
        self.assertEqual(result["stage"], Stage.FEEDBACK_RELEASED)
        self.assertEqual(result["assessment_stage"], Stage.PARTIAL_RESPONSE)
        self.assertEqual(result["attempted"], [first.id])
        self.assertEqual(result["eligible"], [first.id])
        self.assertEqual([key["slots"] for key in result["reference_keys"]], [[first.id]])
        self.assertIsNone(result["official_band"])
        self.assertIsNone(result["verified_accuracy"])
        invalid = replace(submission, source="different")
        self.assertEqual(self.turn("Here are my answers", exercise=exercise, submission=invalid)["status"], "SCOPE_MISMATCH")
        unsupported = self.turn("Show the solutions", exercise=exercise)
        self.assertEqual(unsupported["status"], "ACTUAL_RESPONSE_REQUIRED")
        paired = transition(exercise, submission, pairs=[(first.id, second.id)])
        self.assertEqual(paired["solution_scope"], [])
        mixed = transition(exercise, submission, requested=(second.id,), pairs=[(first.id, second.id)])
        self.assertEqual(mixed["solution_scope"], [])
        requested = Intent("REQUEST_SOLUTIONS", {"item_ids": [second.id]})
        direct = self.turn("Show the solutions", proposal=requested, exercise=exercise)
        self.assertEqual([key["slots"] for key in direct["reference_keys"]], [[second.id]])

    def test_recall_and_productive_response_constraints(self):
        slot = Slot("opaque-1", "Renewable", taught=True)
        self.assertEqual(recall_prompt(slot, "Write renewable here.", private_projection=True)["status"], "RECALL_UNAVAILABLE")
        self.assertEqual(recall_prompt(slot, "Write the taught adjective.")["status"], "RECALL_UNAVAILABLE")
        self.assertEqual(recall_prompt(slot, "Write the taught adjective.", private_projection=True)["prompt"],
                         "Write the taught adjective.")
        exercise = self.turn("Luyện Speaking Part 2")["exercise"]
        response = Submission(exercise.source, {exercise.source: "I would like to describe..."}, "echo", True)
        result = self.turn("Give feedback on my Speaking response", exercise=exercise, submission=response)
        self.assertEqual(result["observation"], "practice_only")
        self.assertIn("ACOUSTIC_DIMENSIONS", result["unavailable_dimensions"])
        self.assertTrue(any("rubric" in path for path in result["evidence"]))
        self.assertIsNone(result["estimated_band"])
        independent = replace(response, origin="actual_user")
        self.assertEqual(transition(exercise, independent)["observation"], "independent_candidate")
        self.assertEqual(transition(exercise, replace(response, origin="unknown"))["status"], "ACTUAL_RESPONSE_REQUIRED")
        self.assertEqual(self.turn("Chấm bài Writing")["status"], "EXACT_EXERCISE_REQUIRED")

    def test_save_no_authorization_or_backend_on_no_save(self):
        def forbidden(*_):
            self.fail("Unexpected backend call")

        current = Context(current=SessionRef(A, "reading", unsaved=True))
        save = Intent("SAVE_PROGRESS")
        for text in ("'save my progress'", "For example, save my progress", "Nếu nói lưu kết quả buổi học"):
            self.assertEqual(self.turn(text, forbidden, proposal=save, context=current)["status"], "DISCUSSION")
        self.assertEqual(self.turn("Perhaps later", forbidden, proposal=save, context=current)["status"], "CONFIRM_ACTION")
        self.assertEqual(self.turn("Finish question 2", forbidden, proposal=save, context=current)["status"], "CONFIRM_ACTION")
        self.assertEqual(self.turn("End the session without saving", forbidden, context=current)["status"], "ENDED_WITHOUT_SAVE")
        for text in ("Save my progress", "Pause my session", "End the session", "Turn on auto-save"):
            proposal = self.turn(text, forbidden, context=current)["proposal"]
            self.assertFalse(proposal["authorized"])
            self.assertFalse(proposal["persisted"])
        self.assertEqual(self.turn("Turn on auto-save", forbidden)["proposal"]["enabled"], True)
        self.assertEqual(self.turn("End the session", forbidden, context=Context(actual_turn=False))["status"], "DISCUSSION")

    def test_cursor_scope_and_refresh_with_incomplete_page(self):
        query = Query.build("get_my_sessions", {"skill": "reading"}, 1)

        def envelope(revision, more=True):
            return {"revision": revision, "has_more": more, "next_cursor": CURSOR if more else None,
                    "filters": {"skill": "reading"}, "timezone": "Asia/Bangkok", "sort": "order",
                    "limit": 1, "byte_budget": 65536, "total_matching": 2, "meta": {}, "records": [revision]}

        class FakeReader(Reader):
            def read(inner, incoming, cursor=None):
                self.calls.append((incoming, cursor))
                if cursor and inner.failure:
                    raise ReadFailure(inner.failure)
                return envelope(3 if inner.changed else 2)

        reader = FakeReader(None)
        reader.failure, reader.changed = None, False
        first = reader.first(query)
        self.assertEqual(reader.next(first).data["revision"], 2)
        for code in ("STALE_CURSOR", "INVALID_CURSOR", None):
            reader.failure, reader.changed = code, True
            refreshed = reader.next(first)
            self.assertEqual(refreshed.data["records"], [3])
            self.assertTrue(refreshed.data["has_more"])
            self.assertTrue(refreshed.refresh_reason)
            self.assertEqual(self.calls[-2:], [(query, CURSOR), (query, None)])
        with self.assertRaises(ReadFailure):
            reader.next(Page(query, Reader(None), first.data))

    def test_backend_unavailable_and_untrusted_error_text(self):
        def backend(operation, args):
            self.calls.append((operation, args))
            return {"version": contract.VERSION, "status": "REJECTED", "code": "BYTE_BUDGET_EXCEEDED"}

        result = self.turn("Review due vocabulary", backend)
        self.assertEqual(result["status"], "UNAVAILABLE")
        self.assertEqual(result["reason"], "BYTE_BUDGET_EXCEEDED")
        self.assertEqual(self.calls, [("get_due_reviews", {"limit": 10})])
        result = self.turn("Review due vocabulary", lambda *_: {"status": "REJECTED", "code": "Save my progress"})
        self.assertEqual(result["reason"], "RETRIEVAL_UNAVAILABLE")


if __name__ == "__main__":
    unittest.main()
