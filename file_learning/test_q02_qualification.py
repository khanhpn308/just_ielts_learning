"""Q02 Tutor & Assessment acceptance; synthetic learner evidence only."""
import unittest
from uuid import UUID

from file_learning.assessment import ASSESSMENT_CATALOG, binding, validate_new_practice
from file_learning.indexes import Builder, Reader
from file_learning.identity import lexical_id, lexical_key
from file_learning.ledger import apply_event, error_group_id
from file_learning.records import validate_lexical_assessment
from file_learning.routing import ROOT, plan, document, resolve_prompt as resolve_pinned_prompt
from file_learning.srs import blank, assess_lexical
from file_learning.test_records import observation
from file_learning.test_srs import event, prior


REPO = "khanhpn308/just_ielts_learning"
PIN = "a" * 40


def source(path, source_id):
    return {"repository": REPO, "commit": PIN, "path": path, "source_id": source_id, "locator": source_id}


def intro(expression, pos, sense, eligibility, source_path, source_id, identifier):
    key = lexical_key(expression, pos, sense)
    kid = lexical_id("vocabulary", key)
    return kid, {
        "kind": "introduction", "observation_id": str(UUID(int=identifier)),
        "local_date": "2026-12-04", "source_refs": [source(source_path, source_id)],
        "payload": {"domain": "lexical", "knowledge_id": kid, "knowledge_kind": "vocabulary",
                    "canonical_key": key, "expression": expression, "topics": ["education_and_learning"],
                    "eligibility": eligibility},
    }


def encounter(kid, source_path, source_id, identifier):
    return {
        "kind": "encounter", "observation_id": str(UUID(int=identifier)),
        "local_date": "2026-12-04", "source_refs": [source(source_path, source_id)],
        "payload": {"domain": "lexical", "knowledge_id": kid, "mode": "encounter"},
    }


def resolve_prompt(material, **kwargs):
    # Explicit local fixture adapter; no claim of a live GitHub read.
    def read(ref):
        if ref["repository"] != REPO or ref["commit"] != PIN:
            raise ValueError("FIXTURE_REF_MISMATCH")
        return document(ref["path"])
    return resolve_pinned_prompt(material, read_prompt=read, **kwargs)


class Q02QualificationTests(unittest.TestCase):
    def test_pinned_prompt_reader_and_exact_request_scope(self):
        path = "knowledge/writing/tasks/WR-AUTH-T2-001.json"
        ref = source(path, "WR-AUTH-T2-001")
        reads = []
        def read(request):
            reads.append(request)
            return document(request["path"])
        result = resolve_pinned_prompt("writing",part="task-2",task_id=ref["source_id"],
                                      source_ref=ref,read_prompt=read)
        self.assertEqual(reads,[ref])
        self.assertEqual(result["prompt_content"],document(path)["prompt"])
        with self.assertRaisesRegex(ValueError,"PINNED_PROMPT_READER_REQUIRED"):
            resolve_pinned_prompt("writing",part="task-2",source_ref=ref)
        with self.assertRaisesRegex(ValueError,"EXACT_PROMPT_MISMATCH"):
            resolve_pinned_prompt("writing",part="task-1",task_id=ref["source_id"],
                                 source_ref=ref,read_prompt=read)
        self.assertEqual(reads,[ref])
        sp=source("knowledge/speaking/tasks/SP-AUTH-001.json","SP-AUTH-001")
        result=resolve_pinned_prompt("speaking",part="part-1",source_ref=sp,read_prompt=read)
        self.assertEqual(reads,[ref,sp])
        self.assertEqual(result["prompt_content"],document(sp["path"])["part_1"])
        self.assertNotIn("part_2",result["prompt_content"])
        self.assertNotIn("part_3",result["prompt_content"])

    def test_exact_writing_task_and_speaking_part_routing(self):
        writing = {
            "task-1": ("WR-AUTH-T1-001", "knowledge/writing/tasks/WR-AUTH-T1-001.json"),
            "task-2": ("WR-AUTH-T2-001", "knowledge/writing/tasks/WR-AUTH-T2-001.json"),
        }
        for part, (task_id, path) in writing.items():
            selected = resolve_prompt("writing", part=part, task_id=task_id,
                                      source_ref=source(path, task_id))
            self.assertEqual((selected["task_id"], selected["part"], selected["path"]),
                             (task_id, part, path))
            self.assertTrue(selected["prompt_content"])
            wrong = "WR-AUTH-T2-001" if task_id == "WR-AUTH-T1-001" else "WR-AUTH-T1-001"
            with self.assertRaisesRegex(ValueError, "EXACT_PROMPT_MISMATCH"):
                resolve_prompt("writing", part=part, task_id=wrong, source_ref=source(path, task_id))
        default_writing = resolve_prompt("writing", source_ref=source(writing["task-2"][1], writing["task-2"][0]))
        self.assertEqual(default_writing["task_id"], "WR-AUTH-T2-001")

        speaking_path = "knowledge/speaking/tasks/SP-AUTH-001.json"
        expected = {"part-1": ("part_1", 4), "part-2": ("part_2", None), "part-3": ("part_3", 3)}
        for part, (key, count) in expected.items():
            selected = resolve_prompt("speaking", part=part, task_id="SP-AUTH-001",
                                      source_ref=source(speaking_path, "SP-AUTH-001"))
            self.assertEqual((selected["task_id"], selected["part"]), ("SP-AUTH-001", part))
            self.assertNotIn("part_1" if part != "part-1" else "part_2", selected["prompt_content"])
            if count is not None:
                self.assertEqual(len(selected["prompt_content"]["questions"]), count)
            else:
                self.assertIn("cue_card_title", selected["prompt_content"])
            self.assertEqual(key, {"part-1":"part_1","part-2":"part_2","part-3":"part_3"}[part])
        default_speaking = resolve_prompt("speaking", source_ref=source(speaking_path, "SP-AUTH-001"))
        self.assertEqual(default_speaking["part"], "part-1")
        with self.assertRaisesRegex(ValueError, "EXACT_PROMPT_MISMATCH"):
            resolve_prompt("speaking", part="part-1", task_id="WR-AUTH-T2-001",
                           source_ref=source(speaking_path, "SP-AUTH-001"))
        with self.assertRaisesRegex(ValueError, "PROMPT_REF_MISMATCH"):
            resolve_prompt("speaking", part="part-1", task_id="SP-AUTH-001",
                           source_ref=source("knowledge/speaking/tasks/other.json", "SP-AUTH-001"))
        with self.assertRaisesRegex(ValueError, "PROMPT_REF_MISMATCH"):
            resolve_prompt("speaking", part="part-1", task_id="SP-AUTH-001",
                           source_ref={**source(speaking_path, "SP-AUTH-001"), "commit":"main"})

    def test_external_writing_submission_is_not_attached_to_default_prompt(self):
        route = plan(["SUBMIT_ANSWERS"], skill="writing", submitted_ids=["external-essay"])
        self.assertFalse(any(path.startswith("knowledge/writing/tasks/") for path in route["learning"]))
        self.assertTrue(any(path == "knowledge/writing/rubrics/writing-band-checklists.md"
                            for path in route["instructions"]))

    def test_authored_reading_is_qualitative_only_and_model_band_is_rejected(self):
        entry = ASSESSMENT_CATALOG["QSET-AUTH-RD01"]
        self.assertEqual(entry["grading_scope"], "QUALITATIVE_SELF_CHECK_ONLY")
        self.assertEqual(entry["key_status"], "TUTOR_AUTHORED_REFERENCE")
        self.assertIs(entry["objective_score_allowed"], False)
        prompt_path, key_path = binding("reading", "QSET-AUTH-RD01")
        ids = entry["question_ids"]
        row = {
            **observation(), "kind": "practice_attempt", "observation_id": str(UUID(int=9001)),
            "source_refs": [source(prompt_path, "QSET-AUTH-RD01")],
            "payload": {"skill":"reading", "task_id":"QSET-AUTH-RD01",
                        "evidence":"{}", "submitted_scope":ids, "limitations":[],
                        "modality":"text", "rubric_ref":source(key_path,"QSET-AUTH-RD01"),
                        "score":{"type":"objective_practice","value":8,"maximum":8,"provenance":"forged"}},
        }
        reads=[]
        with self.assertRaisesRegex(ValueError,"UNVERIFIED_SCORE_EVIDENCE"):
            validate_new_practice(row,lambda ref: reads.append(ref["path"]) or {})
        self.assertEqual(reads,[])
        for skill, task, rubric in (
            ("writing","WR-AUTH-T2-001","knowledge/writing/rubrics/writing-band-checklists.md"),
            ("speaking","SP-AUTH-001","knowledge/speaking/rubrics/speaking-band-checklists.md"),
        ):
            qualitative = {**row, "payload": {**row["payload"], "skill":skill, "task_id":task,
                           "rubric_ref":source(rubric,task), "score":None}}
            validate_new_practice(qualitative,lambda _: self.fail("score:null must not read an answer key"))
            estimated = {**qualitative, "payload": {**qualitative["payload"],
                         "score":{"type":"model_estimated","value":6.5,"maximum":9,"provenance":"checklist"}}}
            with self.assertRaisesRegex(ValueError,"UNVERIFIED_SCORE_EVIDENCE"):
                validate_new_practice(estimated,lambda _: self.fail("unsupported estimate must fail before reads"))

    def test_incidental_reading_and_listening_encounters_do_not_activate_srs(self):
        states = {}
        for index, (path, source_id, expression) in enumerate((
            ("knowledge/reading/passages/PASSAGE-AUTH-RD01.json","PASSAGE-AUTH-RD01","bioswale"),
            ("library/private/staging/normalized/listening_materials/learner_tests/TEST-IELTS-VOL01-01-LIS.json",
             "TEST-IELTS-VOL01-01-LIS","reservation"),
        ), start=9100):
            kid, targeted = intro(expression,"noun","incidental concept","targeted",path,source_id,index)
            apply_event(states, encounter(kid,path,source_id,index+100), "synthetic-install")
            self.assertNotIn(("lexical",kid),states)
            apply_event(states,targeted,"synthetic-install")
            self.assertEqual(states["lexical",kid]["due"],"2026-12-05")

    def test_self_declared_known_is_unscheduled_until_explicit_review_opt_in(self):
        states = {}
        kid, known = intro("curriculum","noun","educational course of study","self_declared_known",
                           "knowledge/vocabulary/topics/education_and_learning.json",
                           "education_and_learning",9201)
        apply_event(states,known,"synthetic-install")
        self.assertIsNone(states["lexical",kid]["due"])
        self.assertEqual(states["lexical",kid]["eligibility"],"self_declared_known")
        _, opt_in = intro("curriculum","noun","educational course of study","targeted",
                          "knowledge/vocabulary/topics/education_and_learning.json",
                          "education_and_learning",9202)
        apply_event(states,opt_in,"synthetic-install")
        self.assertEqual(states["lexical",kid]["eligibility"],"targeted")
        self.assertEqual(states["lexical",kid]["due"],"2026-12-05")

    def test_vietnamese_to_english_form_recall_is_independent_l2_evidence(self):
        row = observation(exercise_kind="form_recall", outcome="recalled", assistance="none",
                          new_context=False, answer="allocate",
                          rationale="Independently translated the Vietnamese meaning into the correct English form.")
        validate_lexical_assessment(row)
        assisted = {**row, "payload":{**row["payload"],"assistance":"hint"}}
        with self.assertRaises(ValueError):
            validate_lexical_assessment(assisted)

    def test_meaning_recall_is_separate_from_spelling_error(self):
        meaning = observation(exercise_kind="meaning_recall", outcome="recalled", assistance="none",
                              new_context=False, answer="learning by repeating without understanding",
                              rationale="Meaning recalled accurately; spelling was not the task objective.")
        spelling = observation(exercise_kind="form_recall", outcome="failed", assistance="none",
                               new_context=False, answer="route learning",
                               rationale="Form recall target was 'rote learning'; spelling mismatch recorded separately.")
        validate_lexical_assessment(meaning)
        validate_lexical_assessment(spelling)

        kid = "SYN-ROTE-LEARNING"
        state = prior("lexical", level=1, stage=0, due="2026-12-04")
        state["knowledge_id"] = kid
        states = {("lexical",kid):state}
        meaning_event = {**meaning, "local_date":"2026-12-04", "observation_id":str(UUID(int=9301)),
                         "payload":{**meaning["payload"],"knowledge_id":kid}}
        apply_event(states,meaning_event,"synthetic-install")
        group = error_group_id("writing","spelling","rote learning")
        error_event = {
            "kind":"error_occurrence","observation_id":str(UUID(int=9302)),"local_date":"2026-12-04",
            "source_refs":meaning["source_refs"],
            "payload":{"group_id":group,"skill":"writing","classification":"spelling","target":"rote learning",
                       "answer":"route learning","correction":"rote learning",
                       "explanation":"The task tested the written form; the semantic meaning was already recalled.",
                       "attempt_id":str(UUID(int=9303)),"knowledge_ids":[kid]},
        }
        apply_event(states,error_event,"synthetic-install")
        self.assertEqual(states["lexical",kid]["level"],2)
        self.assertEqual(states["error",group]["status"],"detected")

    def test_independent_new_context_production_is_productive_for_writing_and_speaking(self):
        for skill, task, prompt_path, rubric_path in (
            ("writing","WR-AUTH-T2-001","knowledge/writing/tasks/WR-AUTH-T2-001.json",
             "knowledge/writing/rubrics/writing-band-checklists.md"),
            ("speaking","SP-AUTH-001","knowledge/speaking/tasks/SP-AUTH-001.json",
             "knowledge/speaking/rubrics/speaking-band-checklists.md"),
        ):
            row = observation(exercise_kind="production", outcome="productive", assistance="none",
                              new_context=True, answer="The school should allocate more time to practical projects.",
                              rationale="Correct lexical item used independently in a new context.")
            row["source_refs"] = [source(prompt_path,task)]
            row["payload"]["rubric_ref"] = source(rubric_path,task)
            validate_lexical_assessment(row)
            for change in ({"new_context":False},{"assistance":"hint"}):
                invalid = {**row,"payload":{**row["payload"],**change}}
                with self.assertRaises(ValueError):
                    validate_lexical_assessment(invalid)

    def test_adaptive_srs_responds_to_failure_then_independent_recall(self):
        before = prior("lexical", level=3, stage=3, due="2026-12-04")
        failed = assess_lexical(before,event("failed","2026-12-04",identifier="q02-fail"))
        self.assertEqual((failed["level"],failed["stage"],failed["due"],failed["lapse_count"]),
                         (0,0,"2026-12-05",1))
        recovered = assess_lexical(failed,event("recalled","2026-12-05",identifier="q02-recall"))
        self.assertEqual((recovered["level"],recovered["stage"],recovered["due"]),
                         (2,1,"2026-12-07"))

    def test_mixed_review_merges_lexical_grammar_and_error_by_priority_without_fixed_ratios(self):
        lexical_high = {**blank("lexical","lex-high"),"due":"2026-12-04","knowledge_kind":"vocabulary",
                        "expression":"allocate","canonical_key":"allocate|verb|assign",
                        "topics":["education_and_learning"],
                        "importance":{"ordinal":5,"evidence":"synthetic IELTS frequency source"}}
        lexical_unranked = {**blank("lexical","lex-unranked"),"due":"2026-12-04","knowledge_kind":"vocabulary",
                            "expression":"curriculum","canonical_key":"curriculum|noun|course",
                            "topics":["education_and_learning"],
                            "importance":{"ordinal":99,"evidence":""}}
        grammar = {**blank("grammar","grammar-1"),"due":"2026-12-03","knowledge_kind":"grammar",
                   "expression":"subject-verb agreement","canonical_key":"subject-verb agreement|pattern|agreement",
                   "topics":["academic_language"]}
        error = {**blank("error","error-1"),"due":"2026-12-04","status":"detected",
                 "skill":"writing","classification":"spelling","target":"rote learning",
                 "occurrence_count":1,"recurrence_count":1}
        states = {(row["domain"],row["knowledge_id"]):row
                  for row in (lexical_high,lexical_unranked,grammar,error)}
        builder = Builder(records_per_page=2,bytes_per_page=4096)
        directories = builder.build(states)
        reader = Reader(lambda path,ref: builder.files[path],commit=PIN,directories=directories,byte_cap=4096)
        first = reader.ranked("2026-12-04",limit=2)
        second = reader.ranked("2026-12-04",limit=2,cursor=first["cursor"])
        self.assertEqual([x["domain"] for x in first["items"]],["error","grammar"])
        self.assertEqual([x["domain"] for x in second["items"]],["lexical","lexical"])
        self.assertEqual([x["id"] for x in second["items"]],["lex-high","lex-unranked"])
        self.assertIsNone(second["cursor"])
        self.assertTrue(first["complete"] and second["complete"])

    def test_adaptive_workload_contract_has_no_fixed_quota_or_forced_choice(self):
        contract = (ROOT / "agent-runtime/contracts/study.md").read_text().lower()
        for phrase in ("high backlog", "low recent independent recall", "learner decides",
                       "fixed daily vocabulary or collocation quotas", "10–15 minute session",
                       "changed exercise form or context", "without carrying any new-item quota",
                       "only on an explicit learner request"):
            self.assertIn(phrase,contract)
