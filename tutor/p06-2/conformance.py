"""Deterministic fixtures. Run with the pinned P06.1 Python dependencies."""
import json
import unittest
from dataclasses import replace
from functools import partial
from pathlib import Path
from unittest.mock import patch

from corpus import Corpus
from feedback import (
    AssessmentMode,
    Exercise,
    LearnerTurn,
    ObservedSubmission,
    Slot,
    Stage,
    Submission,
    recall_prompt,
    transition,
)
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
        context = options.get("context", Context())
        if not (isinstance(text, LearnerTurn) or options.get("exercise")):
            options["context"] = replace(context, assessment=AssessmentMode.CLEAR)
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
        def forbidden(*_):
            self.fail("Default learning must not call learner-state backend")
        self.assertEqual(self.turn("What should I study?", forbidden)["status"], "TEACHING_READY")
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
        actual = LearnerTurn("Here are my answers", exercise)
        result = self.turn(actual, submission=ObservedSubmission(actual, submission))
        self.assertEqual(result["stage"], Stage.FEEDBACK_RELEASED)
        self.assertEqual(result["assessment_stage"], Stage.PARTIAL_RESPONSE)
        self.assertEqual(result["attempted"], [first.id])
        self.assertEqual(result["eligible"], [first.id])
        self.assertEqual([key["slots"] for key in result["reference_keys"]], [[first.id]])
        self.assertIsNone(result["official_band"])
        self.assertIsNone(result["verified_accuracy"])
        invalid = replace(submission, source="different")
        self.assertEqual(self.turn(actual, submission=ObservedSubmission(actual, invalid))["status"], "SCOPE_MISMATCH")
        unsupported = self.turn("Show the solutions", exercise=exercise)
        self.assertEqual(unsupported["status"], "ACTUAL_RESPONSE_REQUIRED")
        paired = transition(exercise, submission, pairs=[(first.id, second.id)])
        self.assertEqual(paired["solution_scope"], [])
        mixed = transition(exercise, submission, requested=(second.id,), pairs=[(first.id, second.id)])
        self.assertEqual(mixed["solution_scope"], [])
        requested = Intent("REQUEST_SOLUTIONS", {"item_ids": [second.id]})
        denied = self.turn("Show the solutions", proposal=requested, exercise=exercise)
        self.assertEqual(denied["status"], "ACTUAL_RESPONSE_REQUIRED")
        direct = self.turn("Show the solutions for question 2", proposal=requested, exercise=exercise)
        self.assertEqual([key["slots"] for key in direct["reference_keys"]], [[second.id]])

    def test_recall_and_productive_response_constraints(self):
        slot = Slot("opaque-1", "Renewable", taught=True)
        self.assertEqual(recall_prompt(slot, "Write renewable here.", private_projection=True)["status"], "RECALL_UNAVAILABLE")
        self.assertEqual(recall_prompt(slot, "Write the taught adjective.")["status"], "RECALL_UNAVAILABLE")
        self.assertEqual(recall_prompt(slot, "Write the taught adjective.", private_projection=True)["prompt"],
                         "Write the taught adjective.")
        exercise = self.turn("Luyện Speaking Part 2")["exercise"]
        response = Submission(exercise.source, {exercise.source: "I would like to describe..."}, "echo", True)
        actual = LearnerTurn("Give feedback on my Speaking response", exercise)
        result = self.turn(actual, submission=ObservedSubmission(actual, response))
        self.assertEqual(result["observation"], "practice_only")
        self.assertIn("ACOUSTIC_DIMENSIONS", result["unavailable_dimensions"])
        self.assertTrue(any("rubric" in path for path in result["evidence"]))
        self.assertIsNone(result["estimated_band"])
        independent = replace(response, origin="actual_user")
        self.assertEqual(transition(exercise, independent)["observation"], "independent_candidate")
        self.assertEqual(transition(exercise, replace(response, origin="unknown"))["status"], "ACTUAL_RESPONSE_REQUIRED")
        self.assertEqual(self.turn("Chấm bài Writing")["status"], "EXACT_EXERCISE_REQUIRED")

    def assert_release(self, call, expected=()):
        with patch.object(self.corpus, "path", wraps=self.corpus.path) as access:
            result = call()
        answer_paths = [entry.args[0] for entry in access.call_args_list
                        if any(segment in entry.args[0].lower() for segment in
                               ("/feedback/", "/answer_keys/", "/answers/", "/samples/", "/models/",
                                "/transcripts/", "/recording_scripts/"))
                        and not entry.args[0].startswith("indexes/")]
        self.assertCountEqual(answer_paths, [path for _, path in expected])
        self.assertCountEqual([tuple(key["slots"]) for key in result.get("reference_keys", [])],
                              [slots for slots, _ in expected])
        return result

    def test_solution_proposals_never_supply_learner_intent(self):
        exercise = self.turn("Reading VOL 6 Test 6 Passage 1")["exercise"]
        proposal = Intent("REQUEST_SOLUTIONS", {"item_ids": [exercise.slots[0].id], "item_numbers": [1]})
        self.assertEqual(classify("Thank you.", proposal), Intent("REQUEST_SOLUTIONS"))
        cases = {
            "thanks-en": "Thank you.",
            "thanks-vi": "Cảm ơn.",
            "unrelated-en": "I have class tomorrow.",
            "unrelated-vi": "Ngày mai tôi đi học.",
            "quoted-en": 'She wrote "Show the solutions for question 1".',
            "quoted-vi": "“Cho mình xem đáp án câu 1 nhé”",
            "hypothetical-en": "If I say show the solutions for question 1, is that clear?",
            "hypothetical-vi": "Giả sử tôi muốn xem đáp án câu 1 thì sao?",
            "negated-en": "Please don't show the solutions for question 1.",
            "negated-vi": "Đừng cho mình xem đáp án câu 1.",
            "ambiguous-en": "Show the solutions",
            "ambiguous-vi": "Cho mình xem đáp án",
            "unclear-range": "Show the solutions for question 1 or 2.",
            "unclear-source": "Show the solutions for question 1 from Passage 2.",
            "additional-clause": "Show the solutions for question 1 only if I ask again.",
        }
        for marker, message in cases.items():
            with self.subTest(case=marker), patch.object(self.corpus, "path") as access:
                result = self.turn(message, exercise=exercise, proposal=proposal)
                access.assert_not_called()
                self.assertNotIn("reference_keys", result)

    def test_reading_release_accesses_exact_scope(self):
        exercise = self.turn("Reading VOL 6 Test 6 Passage 1")["exercise"]
        first, second = exercise.slots[:2]
        paths = self.corpus.load(f"indexes/reading/feedback/{exercise.source}.json")["keys_by_slot"]
        only_first = [((first.id,), paths[first.id])]
        adversarial = {
            "widen": {"item_ids": [first.id, second.id], "item_numbers": [1, 2]},
            "foreign-slot": {"item_ids": ["SLOT-OUTSIDE-EXERCISE"]},
            "source-substitution": {"item_id": "PASSAGE-AUTH-RD01", "source_id": "PASSAGE-AUTH-RD01"},
            "fabricated-flag": {"item_ids": [first.id], "authorized": True, "submitted": True},
        }
        for marker, scope in adversarial.items():
            with self.subTest(case=marker):
                proposal = Intent("REQUEST_SOLUTIONS", scope)
                self.assert_release(partial(self.turn, "Cảm ơn.", exercise=exercise, proposal=proposal))
                self.assert_release(partial(self.turn, "Could you give me the answer to question 1, please?",
                                            exercise=exercise, proposal=proposal), only_first)
        for message in ("Cho mình xem đáp án câu 1 nhé!", "Đáp án câu 1 là gì?", "What's the answer to question 1?"):
            with self.subTest(message=message):
                self.assert_release(partial(self.turn, message, exercise=exercise), only_first)
        self.assertEqual(self.assert_release(lambda: self.turn("Xem đáp án câu 999", exercise=exercise))["status"],
                         "SCOPE_MISMATCH")
        actual = LearnerTurn("Đây là đáp án của tôi: 1 B", exercise)
        answers = {first.id: "B", second.id: " "}
        response = Submission(exercise.source, answers, "actual_user", True)
        answers[second.id] = "unobserved"
        proposal = Intent("SUBMIT_ANSWERS", {"item_ids": [first.id, second.id], "authorized": True})
        result = self.assert_release(lambda: self.turn(actual, submission=ObservedSubmission(actual, response),
                                                       proposal=proposal), only_first)
        self.assertEqual(result["attempted"], [first.id])
        self.assertEqual(result["assessment_stage"], Stage.PARTIAL_RESPONSE)

    def test_feedback_direct_calls_and_turn_reuse(self):
        exercise = self.turn("Reading VOL 6 Test 6 Passage 1")["exercise"]
        alternative = self.turn("Reading PASSAGE-AUTH-RD01")["exercise"]
        first = exercise.slots[0]
        proposal = Intent("REQUEST_SOLUTIONS", {"item_ids": [first.id]})
        response = Submission(exercise.source, {first.id: "B"}, "actual_user", True)
        old = LearnerTurn("Here are my answers", exercise)
        observed = ObservedSubmission(old, response)
        actual = LearnerTurn("Thank you.", exercise)
        request = LearnerTurn("Show the solutions for question 1", exercise)
        cases = {
            "bare-intent": lambda: self.corpus.feedback(proposal, exercise, response),
            "bare-message": lambda: self.corpus.feedback(request.message, exercise),
            "unbound-submission": lambda: self.corpus.feedback(actual, exercise, response),
            "fabricated-submission": lambda: self.turn("Here are my answers", exercise=exercise, submission=response),
            "stale-observation": lambda: self.turn(actual, proposal=proposal, submission=observed),
            "different-turn-same-text": lambda: self.turn(old.message, exercise=exercise, submission=observed),
            "different-exercise": lambda: self.corpus.feedback(request, alternative),
            "route-exercise-swap": lambda: self.turn(request, exercise=alternative),
            "non-learner-input": lambda: self.turn(request, context=Context(actual_turn=False)),
            "stale-active-intent": lambda: self.turn("What next?", exercise=exercise,
                                                   context=Context(active_task=proposal)),
        }
        for marker, call in cases.items():
            with self.subTest(case=marker), patch.object(self.corpus, "path") as access:
                result = call()
                access.assert_not_called()
                self.assertNotIn("reference_keys", result)

    def test_combined_reading_keys_stay_closed_for_partial_scope(self):
        exercise = self.turn("Reading PASSAGE-AUTH-RD01")["exercise"]
        scoped = self.turn("Reading PASSAGE-AUTH-RD01 question 1")["exercise"]
        for active, message in ((exercise, "Cho mình xem đáp án câu 1"),
                                (scoped, "Show all the answers for this exercise")):
            result = self.assert_release(partial(self.turn, message, exercise=active))
            self.assertEqual(result["key_limitation"], "FULL_SCOPE_REQUIRED_FOR_COMBINED_KEY")
        actual = LearnerTurn("Đây là đáp án của tôi", exercise)
        response = Submission(exercise.source, {exercise.slots[0].id: "A"}, "actual_user")
        result = self.assert_release(lambda: self.turn(actual, submission=ObservedSubmission(actual, response)))
        self.assertEqual(result["stage"], Stage.FEEDBACK_RELEASED)
        path = "knowledge/reading/answer_keys/ANS-PASSAGE-AUTH-RD01.json"
        with patch.object(self.corpus, "path", wraps=self.corpus.path) as access:
            result = self.turn("Cho mình xem tất cả đáp án nhé", exercise=exercise)
        self.assertEqual(sum(entry.args == (path,) for entry in access.call_args_list), 1)
        self.assertCountEqual([key["slots"] for key in result["reference_keys"]],
                              [[slot.id] for slot in exercise.slots])

    def test_real_paired_key_requires_both_slots_authorized_together(self):
        exercise = self.turn("Reading VOL 3 Test 5 Passage 2")["exercise"]
        index = self.corpus.load(f"indexes/reading/feedback/{exercise.source}.json")
        pair = index["paired_keys"][0]
        first, second = (next(slot for slot in exercise.slots if slot.id == key) for key in pair["slots"])
        actual = LearnerTurn(f"Show me the answer for question {second.number}", exercise)
        attempt = Submission(exercise.source, {first.id: "B"}, "actual_user")
        self.assert_release(lambda: self.turn(actual, submission=ObservedSubmission(actual, attempt)))
        expected = [(tuple(sorted(pair["slots"])), pair["file"])]
        self.assert_release(lambda: self.turn(f"Xem đáp án câu {first.number} và {second.number}",
                                              exercise=exercise), expected)
        actual = LearnerTurn("Đây là đáp án của tôi", exercise)
        self.assert_release(lambda: self.turn(actual, submission=ObservedSubmission(actual, attempt)))
        attempt_both = Submission(exercise.source, {first.id: "B", second.id: "C"}, "actual_user")
        self.assert_release(lambda: self.turn(actual, submission=ObservedSubmission(actual, attempt_both)), expected)

    def test_listening_writing_speaking_and_recall_release_boundaries(self):
        listening = Exercise("synthetic-listening", "listening", (Slot("l1", number=1), Slot("l2", number=2)))
        writing = self.turn("Luyện Writing Task 1 WR-NB26PR-TASK1-001")["exercise"]
        speaking = self.turn("Luyện Speaking Part 2")["exercise"]
        recall = Exercise("synthetic-recall", "vocabulary", (Slot("v1", "SyntheticRecallTarget", taught=True),),
                          private_projection=True, recall=True)
        for exercise in (listening, writing, speaking, recall):
            with self.subTest(skill=exercise.skill):
                slot = exercise.slots[0]
                model_solutions = Intent("REQUEST_SOLUTIONS", {"item_ids": [slot.id]})
                denied = self.assert_release(partial(self.turn, "Cảm ơn.", exercise=exercise, proposal=model_solutions))
                self.assertNotIn("evidence", denied)
                unavailable = self.assert_release(partial(self.turn, "Show all the answers", exercise=exercise))
                self.assertEqual(unavailable["status"], "SCOPED_SOLUTIONS_UNAVAILABLE")
                actual = LearnerTurn("Đây là đáp án của tôi: one short response", exercise)
                response = Submission(exercise.source, {slot.id: "one short response"}, "actual_user", True)
                result = self.assert_release(partial(self.turn, actual, submission=ObservedSubmission(actual, response)))
                if exercise.skill == "vocabulary":
                    self.assertEqual(result["attempted_count"], 1)
                else:
                    self.assertEqual(result["attempted"], [slot.id])
                self.assertIsNone(result["official_band"])
                self.assertNotIn("SyntheticRecallTarget", str(result))
                if exercise.skill in {"writing", "speaking"}:
                    self.assertTrue(any("rubric" in path for path in result["evidence"]))
                if exercise.skill == "listening":
                    self.assertIn("AUDIO_BASED_ASSESSMENT", result["unavailable_dimensions"])
        for name in ("LEARN_VOCABULARY", "REVIEW_DUE_VOCABULARY", "VIEW_PROGRESS"):
            with self.subTest(recall_model_route=name), patch.object(self.corpus, "path") as access:
                def no_backend(*_):
                    self.fail("Recall reached target-bearing MCP retrieval")

                self.assertEqual(self.turn("Thank you.", no_backend, exercise=recall, proposal=Intent(name))["status"],
                                 "AWAITING_RESPONSE")
                self.assertEqual(self.turn("What next?", no_backend, exercise=recall)["status"], "AWAITING_RESPONSE")
                access.assert_not_called()
        self.assertEqual(self.turn("Học từ vựng")["mode"], "teaching")

    def test_daily_commands_and_source_provenance(self):
        from challenge import backend_document

        # All thirteen learner commands have an actual router entry.
        commands = self.corpus.load("indexes/request_router.json")["commands"]
        for message in ("Xem lộ trình", "Xem tiến độ", "Học từ vựng", "Học collocation",
                        "Học chủ đề Environment", "Ôn tập từ vựng", "Luyện Reading",
                        "Luyện Listening", "Luyện Writing", "Luyện Speaking", "Sửa lỗi sai",
                        "Tiếp tục học", "Lưu kết quả buổi học"):
            with self.subTest(message=message):
                self.assertEqual(classify(message).name, commands[message]["intent"])
        self.assertEqual(classify("Học chủ đề Environment").scope["topic_id"], "environment_and_climate")

        def due(operation, args):
            self.calls.append((operation, args))
            return backend_document(operation, args)

        for message in ("Học từ vựng", "Học collocation"):
            result = self.turn(message, due)
            self.assertEqual(result["status"], "TEACHING_READY")
            self.assertEqual(result["daily_review_status"], "NOT_REQUESTED")
            self.assertTrue(result["banks"])
        self.assertEqual(self.calls, [])

        def empty(operation, args):
            data = backend_document(operation, args)
            if operation == "get_due_reviews":
                data.update(records=[], returned_count=0, total_matching=0,
                            meta={"due": 0, "overdue": 0})
            return data

        for message, bank in (("Học từ vựng", "vocabulary"), ("Học collocation", "collocations")):
            result = self.turn(message, empty)
            self.assertEqual(result["status"], "TEACHING_READY")
            self.assertEqual(result["daily_review_status"], "NOT_REQUESTED")
            self.assertEqual(result["item_history_status"], "UNKNOWN")
            self.assertTrue(result["banks"][bank])
            field = self.corpus.load(f"indexes/{bank}_index.json")["library"]["record_id_field"]
            for record, source in zip(result["banks"][bank], result["record_sources"][bank], strict=True):
                self.assertEqual(source["record_id"], record[field])
                self.assertEqual(source["ref"], self.corpus.ref)
                self.assertTrue(any(json.loads(line)[field] == record[field]
                                    for line in self.corpus.path(source["path"]).read_text(
                                        encoding="utf-8").splitlines()))

        offline = self.turn("Học từ vựng")
        self.assertEqual(offline["daily_review_status"], "NOT_REQUESTED")
        self.assertEqual(offline["item_history_status"], "UNKNOWN")
        self.assertEqual(offline["status"], "TEACHING_READY")

        def forbidden(*_):
            self.fail("Explicit topic should not trigger unrelated due read")

        self.assertEqual(self.turn("Học chủ đề Environment", forbidden)["topic_id"],
                         "environment_and_climate")
        self.assertEqual(self.turn("Hôm nay học gì?", forbidden)["status"], "EVIDENCE_READY")
        self.assertEqual(self.turn("Hôm nay nên học gì?", forbidden)["status"], "EVIDENCE_READY")
        self.assertEqual(self.turn("What next?", forbidden)["status"], "TEACHING_READY")
        self.assertEqual(self.turn("", forbidden, context=Context(default=Intent("VIEW_PROGRESS")))["status"],
                         "TEACHING_READY")
        active = Context(active_task=Intent("LEARN_TOPIC", {"topic_id": "environment_and_climate"}))
        self.assertEqual(self.turn("Tiếp tục học", forbidden, context=active)["status"],
                         "CURRENT_ACTIVITY_AVAILABLE")
        self.assertEqual(self.turn("Sửa lỗi sai", forbidden, context=Context(current_errors_available=True))["status"],
                         "CURRENT_ERRORS_AVAILABLE")
        self.assertEqual(self.turn("Từ đã học hôm nay", forbidden,
                                   context=Context(current_vocabulary_available=True))["status"],
                         "CURRENT_VOCABULARY_AVAILABLE")
        saved = self.turn("Tiếp tục phiên học đã lưu", due, context=active)
        self.assertNotEqual(saved["status"], "CURRENT_ACTIVITY_AVAILABLE")
        before = len(self.calls)
        self.assertEqual(self.turn("Hôm nay ôn gì?", due)["pages"][0].query.operation, "get_due_reviews")
        self.assertEqual(self.calls[before:], [("get_due_reviews", {"limit": 10})])
        due_only = self.turn("Ôn tập từ vựng", empty)
        self.assertNotIn("banks", due_only)
        self.assertEqual(due_only["pages"][0].data["records"], [])
        self.assertEqual(self.turn("Sửa lỗi sai", due)["pages"][0].query.operation, "get_open_errors")

    def test_daily_recovery_and_manual_save_mock(self):
        from challenge import backend_document

        current = SessionRef(A, "reading")
        context = Context(current=current)
        resumed = self.turn("Tiếp tục học", backend_document, context=context)
        self.assertEqual(resumed["status"], "PAUSED_CHECKPOINT")
        self.assertEqual(resumed["session_id"], A)
        row = resumed["checkpoint"].data["records"][0]
        self.assertTrue(row["current_item"])
        self.assertTrue(row["next_action"])
        proposal = self.turn("Lưu kết quả buổi học", backend_document, context=context)
        self.assertEqual(proposal["status"], "PROPOSAL_ONLY")
        self.assertEqual(proposal["proposal"]["action"], "SAVE_PROGRESS")
        self.assertFalse(proposal["proposal"]["authorized"])
        self.assertFalse(proposal["proposal"]["persisted"])
        self.assertEqual(self.turn("Tiếp tục học")["reason"], "CAPABILITY_UNAVAILABLE")
        # A new chat cannot infer completion or authorize a save from history alone.
        self.assertEqual(self.turn("Lưu kết quả buổi học")["status"], "ACTUAL_SESSION_CONTEXT_REQUIRED")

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
