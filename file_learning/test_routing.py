import unittest

from file_learning.identity import lexical_id, lexical_key, validate_lexical_key
from file_learning.routing import ROOT, ROUTER, plan, recognize


class RoutingTests(unittest.TestCase):
    def test_natural_intents_and_compound(self):
        samples = {
            "Học từ vựng": "LEARN_VOCABULARY",
            "Học chủ đề Environment": "LEARN_TOPIC",
            "Hôm nay học gì?": "GET_STUDY_PLAN",
            "Hôm nay ôn gì?": "REVIEW_DUE",
            "Luyện Reading": "PRACTICE_READING",
            "Chấm bài Writing": "SUBMIT_ANSWERS",
            "Xem lỗi sai": "REVIEW_ERRORS",
            "Xem tiến độ": "GET_PROGRESS",
            "Lưu kết quả buổi học": "SAVE_SESSION",
            "Tiếp tục học": "RESUME_SESSION",
            "Cập nhật học liệu": "SYNC_UPSTREAM",
        }
        for phrase, intent in samples.items():
            self.assertEqual(recognize(phrase), (intent,))
        self.assertEqual(recognize("Xem lộ trình và học từ vựng"), ("GET_ROADMAP", "LEARN_VOCABULARY"))
        self.assertEqual(recognize('“Lưu kết quả buổi học” là câu gì?'), ())
        self.assertEqual(recognize("My answer is TRUE.", active_exercise=True), ("SUBMIT_ANSWERS",))

    def test_scope_and_development_exclusion(self):
        for intent in ROUTER["intents"]:
            with self.subTest(intent=intent):
                route = plan([intent])
                self.assertEqual(route["answers"], ())
                for path in (*route["instructions"], *route["learning"]):
                    self.assertTrue((ROOT / path).is_file(), path)
                    self.assertNotIn(path.split("/")[0], {"docs", "pilot", "file_learning", ".github"})
                    self.assertNotIn("answer_keys", path)
                    self.assertNotIn("transcripts", path)
        self.assertEqual(plan(["GET_STUDY_PLAN", "GET_ROADMAP"])["state"], ())
        self.assertEqual(len(plan(["PRACTICE_READING", "LEARN_VOCABULARY"])["state"]), 5)
        self.assertEqual(plan(["LEARN_VOCABULARY"], active_session=True)["state"], ())
        reading = plan(["START_PRACTICE"], skill="reading", tracked=False)
        self.assertEqual((reading["state"], reading["answers"]), ((), ()))
        self.assertIn("knowledge/reading/passages/PASSAGE-AUTH-RD01.json", reading["learning"])
        self.assertEqual(plan(["RESUME_SESSION"], in_chat_resume=True)["state"], ())
        self.assertEqual(plan(["LEARN_TOPIC"], topic="environment_and_climate")["learning"],
                         ("knowledge/vocabulary/topics/environment_and_climate.json",))

    def test_answer_paths_after_matching_complete_submission(self):
        from file_learning.routing import document

        exercise = "QSET-AUTH-RD01"
        key = document(ROUTER["assessment_catalog"])[exercise]
        self.assertEqual(plan(["PRACTICE_READING"], exercise_id=exercise)["answers"], ())
        from file_learning.assessment import binding
        path = binding("reading", exercise)[0]
        ref = dict(repository="example/fixture", commit="a"*40, path=path, source_id=exercise)
        prompt = {"skill":"reading","question_set_id":exercise,
                  "groups":[{"questions":[{"question_id":x} for x in key["question_ids"]]}]}
        args = dict(skill="reading", exercise_id=exercise, prompt_ref=ref,
                    read_prompt=lambda _: prompt)
        self.assertNotIn(key["path"], plan(["SUBMIT_ANSWERS"], **args,
                                           submitted_ids=key["question_ids"][:1])["answers"])
        self.assertEqual(plan(["SUBMIT_ANSWERS"], **args,
                              submitted_ids=key["question_ids"])["answers"][-1], key["path"])
        route = plan(["SUBMIT_ANSWERS"], skill="writing", submitted_ids=["essay"])
        self.assertEqual(route["state"], ())
        self.assertTrue(route["instructions"][-1].startswith("knowledge/writing/"))
        self.assertFalse(any("speaking" in path for path in route["instructions"]))

    def test_canonical_key_separates_kind_pos_and_sense(self):
        a = lexical_key("  Ｒｅｃｏｒｄ ", "verb", "store|audio")
        self.assertEqual(a, "record|verb|store%7Caudio")
        self.assertEqual(a, lexical_key("record", "verb", "store|audio"))
        validate_lexical_key("record", a)
        for invalid in ("record|verb|store%7caudio", "forage|verb|store%7Caudio"):
            with self.assertRaisesRegex(ValueError, "INVALID_LEXICAL_KEY"):
                validate_lexical_key("record", invalid)
        self.assertNotEqual(a, lexical_key("record", "noun", "store|audio"))
        self.assertNotEqual(a, lexical_key("record", "verb", "store%7Caudio"))
        self.assertNotEqual(lexical_id("vocabulary", a), lexical_id("collocation", a))
        self.assertEqual(lexical_id("vocabulary", a, {("vocabulary", a): "preserved"}), "preserved")
