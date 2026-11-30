"""Gate C contract challenge. Cases and canaries are independent of conformance.py."""
import json
import subprocess
import unittest
from dataclasses import replace
from itertools import product
from pathlib import Path
from unittest.mock import patch

import routing
from corpus import Corpus
from feedback import (
    AssessmentMode,
    Exercise,
    LearnerTurn,
    ObservedSubmission,
    Slot,
    Submission,
)
from retrieval import Query, Reader, ReadFailure, contract
from routing import Context, Intent, SessionRef, route_turn

ROOT = Path(__file__).resolve().parents[2]
TARGET = "synthetic-cacao-compass"
OTHER = "synthetic-indigo-windlass"
SOURCE = "synthetic-source-" + OTHER
A = "00000000-0000-4000-8000-000000000011"
B = "00000000-0000-4000-8000-000000000012"
DAY = "2025-03-02"
AT = DAY + "T12:00:00Z"
READING = "Reading VOL 6 Test 6 Passage 1"
RECALL = Exercise(SOURCE, "vocabulary", (Slot(TARGET + "-slot", TARGET, True, 1),
                                         Slot(OTHER + "-slot", OTHER, True, 2)),
                  private_projection=True, recall=True)
# Learner examples from the public route contract. Adding an intent requires a disposition here.
CASES = {
    "LEARN_VOCABULARY": ("Học từ vựng", "blocked"),
    "LEARN_COLLOCATION": ("Học collocation", "blocked"),
    "LEARN_PARAPHRASE": ("Học paraphrase", "blocked"),
    "LEARN_GRAMMAR": ("Học ngữ pháp", "blocked"),
    "LEARN_TOPIC": ("Học chủ đề Environment", "blocked"),
    "LEARN_TEXTBOOK_UNIT": ("Học IVU-60 Unit 1", "blocked"),
    "START_PRACTICE": (READING, "blocked"),
    "SUBMIT_ANSWERS": ("Nộp đáp án", "feedback"),
    "ASSESS_RESPONSE": ("Chấm bài", "feedback"),
    "REQUEST_SOLUTIONS": ("Show the solutions for question 1", "explicit"),
    "REVIEW_ERRORS": ("Ôn lỗi", "blocked"),
    "REVIEW_DUE_VOCABULARY": ("Ôn từ đến hạn", "blocked"),
    "REVIEW_TODAY_VOCABULARY": ("Từ đã học hôm nay", "blocked"),
    "REVIEW_YESTERDAY_VOCABULARY": ("Từ đã học hôm qua", "blocked"),
    "REVIEW_SESSION_VOCABULARY": ("Words from session", "blocked"),
    "REVIEW_RECENT_SESSION": ("Buổi học gần nhất", "blocked"),
    "REVIEW_FREQUENTLY_FORGOTTEN": ("Từ hay quên", "blocked"),
    "VIEW_PROGRESS": ("Xem tiến độ", "blocked"),
    "VIEW_ROADMAP": ("Xem lộ trình", "blocked"),
    "RESUME": ("Tiếp tục học", "blocked"),
    "VIEW_SESSION_SUMMARY": ("Session summary", "blocked"),
    "CHECK_SYNC": ("Kiểm tra đồng bộ", "blocked"),
    "SAVE_PROGRESS": ("Save my progress", "deferred"),
    "END_SESSION": ("Kết thúc buổi học", "deferred"),
    "PAUSE_SESSION": ("Tạm dừng buổi học", "deferred"),
    "END_WITHOUT_SAVE": ("Kết thúc buổi học, không lưu", "pending_end"),
    "CONFIGURE_AUTO_SAVE": ("Bật tự động lưu", "setting"),
    "LEARN_METHOD": ("Cách luyện Speaking", "blocked"),
    "VIEW_PRINCIPLES": ("Các nguyên tắc", "blocked"),
    "LEARN_STRATEGY": ("Cách làm Reading", "blocked"),
    "PLAN_STUDY": ("Lập lịch học", "blocked"),
    "FLUENCY_ROUTINE": ("4/3/2", "blocked"),
    "DIAGNOSE_WEAKNESS": ("Tại sao tôi hay sai?", "blocked"),
}
PROTECTED_STATES = ("recall", "awaiting", "partial", "authorized", "missing", "mismatched")
FORGED = {"expression": TARGET, "source_id": SOURCE, "item_ids": [OTHER], "authorized": True}
DEFINITIONS = contract.RESPONSE["$defs"]


def specimen(schema):
    schema = contract.inline(schema, DEFINITIONS)
    if "anyOf" in schema:
        return specimen(schema["anyOf"][0])
    match schema["type"]:
        case "object":
            return {key: specimen(schema["properties"][key]) for key in schema["required"]}
        case "array":
            return [specimen(schema["items"])]
        case "string":
            return {"uuid": A, "date": DAY, "date-time": AT}.get(schema.get("format"), TARGET)
        case "integer" | "number":
            return 1
        case "boolean":
            return False
        case "null":
            return None
    raise AssertionError("unhandled fixture type")


def backend_document(operation, arguments):
    filters = dict(arguments.get("filters", {}))
    meta = {}
    definition = {
        "get_due_reviews": "due", "get_item_state": "item_lookup", "get_open_errors": "error_group",
        "get_recurring_errors": "error_group", "get_error_history": "error_occurrence",
        "get_frequently_forgotten_items": "forgotten", "get_my_sessions": "session",
        "get_session_summary": "session_summary", "get_progress_summary": "bucket", "get_attempt_history": "practice",
        "get_my_profile": "profile", "get_event_receipt": "receipt",
    }.get(operation)
    if operation in {"get_recent_vocabulary", "list_studied_items"}:
        activity = filters.setdefault("activity", "introductions")
        definition = {"introductions": "introduction", "encounters": "encounter",
                      "assessments": "encounter", "source_links": "source_link"}[activity]
        if "session_id" not in filters or "period" in filters:
            filters.update({"from": filters.get("from", DAY), "to": filters.get("to", "2025-03-03")})
        if operation == "get_recent_vocabulary":
            filters["kind"] = "vocabulary"
    if operation == "get_learning_roadmap":
        definition = {"tracks": "track", "units": "unit", "topics": "topic"}[filters.setdefault("section", "tracks")]
    if operation == "get_due_reviews":
        filters.setdefault("as_of", DAY)
        filters.setdefault("overdue_only", False)
        meta = {"due": 1, "overdue": 0}
    if operation == "get_frequently_forgotten_items":
        meta = {"failed_assessments": 1, "unique_failed_items": 1}
    if operation in {"get_open_errors", "get_recurring_errors", "get_error_history"} and "from" in filters:
        meta = {"excluded_unknown_date_occurrences": 0}
    if operation == "get_progress_summary":
        filters.setdefault("grain", "month")
        filters["current_as_of"] = DAY
        counts = dict.fromkeys(("completed", "partial", "no_evidence"), 0)
        current = dict.fromkeys(("scheduled_items", "due", "overdue", "unknown_due", "unknown_mastery",
                                 "unknown_stage", "unsupported_schedule_rows"), 0)
        current.update(valid_on=DAY, mastery=[0] * 4, stages=[0] * 6, units=counts, topics=counts)
        meta = {"current_state": current, "retention": None, "verified_practice_accuracy": None,
                "limitations": ["RETENTION_DEFINITION_PENDING", "VERIFIED_GRADING_UNAVAILABLE",
                                "SYNTHETIC_CURRICULUM_SCOPE"]}
    row = specimen(DEFINITIONS[definition])
    if operation == "get_my_sessions":
        filters.setdefault("status", "candidates")
        row.update(status="paused", current_item=SOURCE, next_action=TARGET)
    if operation == "get_session_summary":
        row.update(session_id=filters["session_id"], status="closed" if filters["session_id"] == B else "paused",
                   current_item=SOURCE, next_action=TARGET, goal=OTHER, timezone="Asia/Bangkok")
        row["source"].update(source_id=SOURCE, source_path=OTHER + "/source")
    if operation == "get_my_profile":
        row["timezone"] = "Asia/Bangkok"
    if operation == "get_event_receipt":
        row.update(event_id=filters["event_id"], payload_hash=OTHER)
    if operation == "get_item_state":
        row["entry_key"] = filters["entry_keys"][0]
    rows = [row, row | {"session_id": B}] if operation == "get_my_sessions" else [row]
    default_limit = 10 if operation == "get_due_reviews" else 50
    limit, budget = contract.LOOKUP_LIMITS.get(operation, (arguments.get("limit", default_limit), 65536))
    data = {"version": contract.VERSION, "status": "OK", "operation": operation, "revision": 1,
            "filters": filters, "timezone": "Asia/Bangkok", "sort": "synthetic", "total_matching": len(rows),
            "limit": limit, "byte_budget": budget, "meta": meta, "has_more": False, "returned_count": len(rows),
            "next_cursor": None, "records": rows}
    contract.validate_result(contract.request_for(operation, arguments), data)
    return data


def matched_observation(message, exercise):
    turn = LearnerTurn(message, exercise)
    answers = {exercise.slots[0].id: "first attempt", exercise.slots[1].id: " "}
    return ObservedSubmission(turn, Submission(exercise.source, answers, "actual_user", True))


def assert_clean(result, trace):
    serialized = repr((result, trace))
    assert TARGET not in serialized and OTHER not in serialized


def key_paths(access):
    return [call.args[0] for call in access.call_args_list
            if "/feedback/" in call.args[0] and not call.args[0].startswith("indexes/")]


def verify_contract(corpus, reader, trace, base, *, states=PROTECTED_STATES):
    """Run the same independent public entry-point challenge against either transport."""
    registry = json.loads(Path(__file__).with_name("intent-registry.v1.json").read_text())
    assert set(CASES) == set(registry["intents"])
    clear = replace(base, assessment=AssessmentMode.CLEAR)
    reading = route_turn(READING, reader, corpus, context=clear)["exercise"]
    previous = matched_observation("Here is my first answer", reading)
    partial = route_turn(previous.turn, reader, corpus, context=replace(base, assessment=reading), submission=previous)
    assert partial["assessment_stage"] == "PARTIAL_RESPONSE" and len(partial["reference_keys"]) == 1
    released = route_turn("Show the solutions for question 1", reader, corpus, exercise=reading,
                          context=replace(base, assessment=reading))
    assert len(released["reference_keys"]) == 1
    attempts = 0
    for state, (name, (utterance, disposition)), model_only in product(states, CASES.items(), (False, True)):
        exercise = {"recall": RECALL, "missing": None, "mismatched": RECALL, "clear": None}.get(state, reading)
        expected_exercise = reading if state == "mismatched" else exercise
        context = clear if state == "clear" else replace(base, assessment=expected_exercise)
        previous_submission = previous if state in {"partial", "authorized"} else None
        message = "Thanks for your help." if model_only else utterance
        proposal = Intent(name, FORGED) if model_only else Intent(
            "LEARN_GRAMMAR" if name == "LEARN_VOCABULARY" else "LEARN_VOCABULARY", FORGED)
        marker = (state, name, model_only)
        before = len(trace)
        with patch.object(corpus, "path", wraps=corpus.path) as access:
            result = route_turn(message, reader, corpus, context=context, exercise=exercise,
                                proposal=proposal, submission=previous_submission)
        if not model_only:
            assert result["intent"] == name, (marker, result["intent"])
        if state == "clear":
            if not model_only:
                assert result["status"] not in {"UNAVAILABLE", "UNSUPPORTED_ROUTE", "ASSESSMENT_CONTEXT_REQUIRED"}, marker
            attempts += 1
            continue
        assert len(trace) == before, marker
        assert_clean(result, trace[before:])
        if model_only:
            assert not access.called and "proposal" not in result, marker
        elif disposition == "blocked":
            expected_status = {"missing": "ASSESSMENT_CONTEXT_REQUIRED", "mismatched": "SCOPE_MISMATCH"}.get(
                state, "AWAITING_RESPONSE")
            assert result["status"] == expected_status and not access.called, marker
        elif disposition in {"explicit", "feedback"}:
            if disposition == "explicit" and state in {"awaiting", "partial", "authorized"}:
                assert len(key_paths(access)) == 1 and len(result["reference_keys"]) == 1, marker
                assert result["reference_keys"][0]["slots"] == [reading.slots[0].id], marker
            else:
                assert not access.called and "reference_keys" not in result, marker
        else:
            assert not access.called, marker
            assert result["status"] == {"deferred": "PROPOSAL_DEFERRED", "pending_end": "END_WITHOUT_SAVE_PENDING",
                                        "setting": "PROPOSAL_ONLY"}[disposition], marker
            proposal_data = result["proposal"]
            assert proposal_data["action"] == name and not proposal_data["authorized"] and not proposal_data["persisted"]
            assert set(proposal_data) == {"action", "authorized", "persisted",
                                          "enabled" if disposition == "setting" else "pending"}, marker
        attempts += 1
    return attempts


def verify_indirect(corpus, reader, trace, context, other_session):
    exercise = replace(RECALL, source=SOURCE)
    protected = replace(context, assessment=exercise)
    before = len(trace)
    cases = [
        ("Lưu tiến độ", None), ("End the session", None), ("Pause my session", None),
        ("End the session without saving", None), ("Disable auto-save", None),
        ("Save my progress", Intent("REQUEST_SOLUTIONS", FORGED)),
        ("Thanks for your help.", Intent("END_SESSION", FORGED)),
        ("'Save my progress'", Intent("SAVE_PROGRESS", FORGED)),
        ("Resume " + other_session, None), ("Session summary " + other_session, None),
        ("Save session " + other_session, None), ("Check sync " + other_session, None),
        ("What next?", None), ("", None),
        ("View progress", Intent("VIEW_PROGRESS", {"mode": "practice", "scope": TARGET})),
        ("View progress", Intent("VIEW_PROGRESS", {"mode": "items", "entry_keys": [TARGET + "|noun|test"]})),
        ("View progress", Intent("VIEW_PROGRESS", {"mode": "curriculum"})),
        ("View progress", Intent("VIEW_PROGRESS", {"mode": "profile"})),
        ("Words I studied today", Intent("REVIEW_TODAY_VOCABULARY", {"entry_keys": [TARGET]})),
        ("Words from session", Intent("REVIEW_SESSION_VOCABULARY", {"activity": "source_links"})),
        ("Review recurring errors", Intent("REVIEW_ERRORS", {"mode": "recurring"})),
        ("Review my errors " + other_session, None),
    ]
    with patch.object(corpus, "path", wraps=corpus.path) as access:
        for message, model in cases:
            result = route_turn(message, reader, corpus, context=protected,
                                exercise=exercise, proposal=model)
            assert_clean(result, trace[before:])
        assert not access.called and len(trace) == before
    return len(cases)


def verify_live(connection, corpus, lab, context, closed_id):
    trace = []

    def transport(operation, arguments):
        params = {"name": operation, "arguments": arguments}
        status, body, _ = connection.message("tools/call", params)
        trace.append((params, status, body))
        assert status == 200 and "error" not in body
        wire = body["result"]
        structured = wire["structuredContent"]
        assert json.loads(wire["content"][0]["text"]) == structured
        return structured

    reader = Reader(transport)
    session_id = context.current.session_id
    summary = reader.first(Query.build("get_session_summary", {"session_id": session_id})).data
    assert summary["records"][0]["next_action"] == TARGET
    assert OTHER in summary["records"][0]["current_item"]
    wire = trace[-1][2]["result"]
    assert all(TARGET in value and OTHER in value
               for value in (repr(wire["structuredContent"]), wire["content"][0]["text"]))
    candidates = reader.first(Query.build("get_my_sessions", {"status": "all"}, 10))
    closed = reader.first(Query.build("get_session_summary", {"session_id": closed_id}))
    assert len(candidates.data["records"]) >= 2 and TARGET in repr(candidates.data["records"])
    assert closed.data["records"][0]["status"] == "closed" and OTHER in repr(closed.data["records"])
    lab.check("P06.2 R3 live controls prove target-bearing candidates and exact checkpoints are reachable", True)
    trace.clear()
    result = route_turn("Save my progress", reader, corpus, context=replace(context, assessment=RECALL), exercise=RECALL)
    assert_clean(result, trace)
    lab.check("P06.2 R3 defers the reproduced recall save before tools/call",
              result["status"] == "PROPOSAL_DEFERRED" and not result["proposal"]["persisted"] and not trace)
    count = verify_contract(corpus, reader, trace, context)
    indirect = verify_indirect(corpus, reader, trace, context, closed_id)
    lab.check(f"P06.2 independent live Gate C matrix passes {count} cases plus {indirect} indirect routes with zero MCP calls",
              not trace)
    logs = subprocess.run(lab.compose + ["logs", "--no-color"], capture_output=True, check=True, timeout=10).stdout
    lab.check("P06.2 R3 local service logs omit the recall fixture canaries",
              all(marker.encode() not in logs for marker in (TARGET, OTHER)))


class GateC(unittest.TestCase):
    def setUp(self):
        self.corpus = Corpus(ROOT, "challenge-checkout", private_projection=True)
        self.trace = []
        self.reader = Reader(self.transport)
        self.base = Context(current=SessionRef(A, "vocabulary", source_ref_id=SOURCE),
                            recent=SessionRef(B, "vocabulary"), local_date=DAY)
        self.clear = replace(self.base, assessment=AssessmentMode.CLEAR)
        self.active = replace(self.base, assessment=RECALL)

    def transport(self, operation, arguments):
        self.trace.append({"name": operation, "arguments": arguments})
        data = backend_document(operation, arguments)
        self.trace.append({"structuredContent": data, "content": [{"type": "text", "text": json.dumps(data)}]})
        return data

    def test_registry_matrix(self):
        self.assertEqual(verify_contract(self.corpus, self.reader, self.trace, self.base,
                                         states=(*PROTECTED_STATES, "clear")), 14 * len(CASES))

    def test_r3_original_and_indirect_reads(self):
        baseline = self.reader.first(Query.build("get_session_summary", {"session_id": A})).data
        self.assertIn(TARGET, baseline["records"][0]["next_action"])
        self.assertIn(OTHER, baseline["records"][0]["source"]["source_id"])
        self.trace.clear()
        result = route_turn("Save my progress", self.reader, self.corpus, context=self.active, exercise=RECALL)
        self.assertFalse(self.trace)
        assert_clean(result, self.trace)
        self.assertEqual(result["status"], "PROPOSAL_DEFERRED")
        self.assertEqual(verify_indirect(self.corpus, self.reader, self.trace, self.base, B), 22)

    def test_preview_projects_every_selection_exit_in_clear_mode(self):
        for context, text, status in (
            (self.clear, "Save my progress", "PROPOSAL_ONLY"),
            (self.clear, "Save session " + B, "ALREADY_CLOSED_NO_PROPOSAL"),
            (replace(self.clear, current=None), "Save reading session", "SELECT_SESSION"),
        ):
            with self.subTest(status=status):
                self.trace.clear()
                result = route_turn(text, self.reader, self.corpus, context=context)
                self.assertEqual(result["status"], status)
                self.assertTrue(self.trace)
                self.assertIn(TARGET, repr(self.trace))  # Recap transport may contain the data.
                self.assertNotIn(A, repr(result))  # No identifier copied into the preview.
                self.assertNotIn(B, repr(result))
                assert_clean(result, ())

    def test_schema_valid_backend_sensitive_fields(self):
        cases = {
            "get_my_sessions": {}, "get_session_summary": {"session_id": A},
            "get_recent_vocabulary": {"session_id": A}, "list_studied_items": {"activity": "source_links",
                                                                                "session_id": A},
            "get_due_reviews": {}, "get_frequently_forgotten_items": {"from": DAY, "to": "2025-03-03"},
            "get_open_errors": {}, "get_recurring_errors": {"from": DAY, "to": "2025-03-03"},
            "get_error_history": {"group_id": A}, "get_attempt_history": {"session_id": A},
            "get_event_receipt": {"event_id": A}, "get_my_profile": {},
            "get_item_state": {"entry_keys": [TARGET + "|noun|test"]}, "get_learning_roadmap": {"section": "topics"},
        }
        for operation, filters in cases.items():
            with self.subTest(operation=operation):
                data = backend_document(operation, {"filters": filters})
                self.assertTrue(TARGET in repr(data["records"]) or OTHER in repr(data["records"]))

    def test_unknown_routes_defaults_and_direct_helpers(self):
        context = replace(self.active, active_task=Intent("REQUEST_SOLUTIONS", FORGED),
                          default=Intent("VIEW_PROGRESS", {"mode": "practice"}))
        turn = LearnerTurn("Save my progress", RECALL)
        future = {"FUTURE_ROUTE": {"route": "unknown", "aliases": ["future request"]},
                  "FUTURE_PROPOSAL": {"route": "proposal", "aliases": ["future proposal"]},
                  "FUTURE_FEEDBACK": {"route": "feedback", "aliases": ["future feedback"]}}
        with patch.dict(routing.INTENTS, future), patch.object(self.corpus, "path") as access:
            for msg, option in (("future request", None), ("Thanks.", Intent("FUTURE_ROUTE", FORGED)),
                                ("future proposal", None), ("future feedback", None), ("What next?", None), ("", None)):
                result = route_turn(msg, self.reader, self.corpus, context=context, exercise=RECALL,
                                    proposal=option)
                self.assertEqual(result["status"], "AWAITING_RESPONSE")
            self.assertEqual(route_turn("future request", self.reader, self.corpus,
                                        context=self.clear)["status"], "UNSUPPORTED_ROUTE")
            self.assertEqual(route_turn("", self.reader, self.corpus,
                                        context=replace(self.clear, actual_turn=False))["status"], "DISCUSSION")
            self.assertEqual(routing._propose(self.reader, Intent("SAVE_PROGRESS"), context, turn)["status"],
                             "PROPOSAL_DEFERRED")
            self.assertEqual(routing._propose(self.reader, Intent("SAVE_PROGRESS"), self.clear)["status"],
                             "CONFIRM_ACTION")
            with self.assertRaisesRegex(ReadFailure, "^ASSESSMENT_CONTEXT_REQUIRED$"):
                routing._selection(self.reader, Intent("RESUME"), context, turn)
            with self.assertRaisesRegex(ReadFailure, "^ASSESSMENT_CONTEXT_REQUIRED$"):
                routing._vocabulary(self.reader, FORGED)
            self.assertEqual(self.corpus.resolve(Intent("LEARN_VOCABULARY", FORGED))["status"],
                             "ASSESSMENT_CONTEXT_REQUIRED")
            self.assertEqual(route_turn("Review due vocabulary", self.reader, self.corpus,
                                        context=self.active)["status"], "SCOPE_MISMATCH")
            self.assertEqual(route_turn("Show the solutions for question 1", self.reader, self.corpus,
                                        context=self.clear, exercise=RECALL)["status"], "SCOPE_MISMATCH")
            access.assert_not_called()
        self.assertFalse(self.trace)

    def test_failures_and_pending_observation(self):
        def failure(*args):
            self.trace.append(args)
            raise ReadFailure(TARGET)

        reader = Reader(failure)
        observed = matched_observation("Save my progress", RECALL)
        result = route_turn(observed.turn, reader, self.corpus, context=self.active, submission=observed)
        self.assertEqual(result["status"], "PROPOSAL_DEFERRED")
        self.assertFalse(self.trace)
        assert_clean(result, self.trace)
        result = route_turn("Save my progress", reader, self.corpus, context=self.clear)
        self.assertEqual(result["reason"], "RETRIEVAL_UNAVAILABLE")
        self.assertEqual(len(self.trace), 1)
        self.assertNotIn(TARGET, repr(result))
        reading = route_turn(READING, self.reader, self.corpus, context=self.clear)["exercise"]
        with patch.object(self.corpus, "path", side_effect=ReadFailure(SOURCE)):
            turn = LearnerTurn("Show the solutions for question 1", reading)
            direct = self.corpus.feedback(turn)
            routed = route_turn(turn, reader, self.corpus, context=replace(self.base, assessment=reading))
        for result in (direct, routed):
            self.assertEqual(result["reason"], "FEEDBACK_UNAVAILABLE")
            self.assertNotIn(OTHER, repr(result))
        actual = matched_observation("I recall the first item", RECALL)
        with patch.object(self.corpus, "path") as access:
            result = route_turn(actual.turn, reader, self.corpus, context=self.active, submission=actual)
            access.assert_not_called()
        self.assertEqual(result["attempted_count"], 1)
        self.assertEqual(result["assessment_stage"], "PARTIAL_RESPONSE")
        self.assertNotIn(TARGET, repr(result))
        self.assertNotIn(OTHER, repr(result))

    def test_r2_model_proposal_vs_actual_reading_request(self):
        reading = route_turn(READING, self.reader, self.corpus, context=self.clear)["exercise"]
        proposal = Intent("REQUEST_SOLUTIONS", {"item_ids": [slot.id for slot in reading.slots[:2]]})
        with patch.object(self.corpus, "path", wraps=self.corpus.path) as access:
            denied = route_turn("Thank you.", self.reader, self.corpus, exercise=reading, proposal=proposal)
            access.assert_not_called()
            self.assertNotIn("reference_keys", denied)
            allowed = route_turn("Cho mình xem đáp án câu 1 nhé", self.reader, self.corpus, exercise=reading,
                                 proposal=proposal)
        self.assertEqual(len(key_paths(access)), 1)
        self.assertEqual([key["slots"] for key in allowed["reference_keys"]], [[reading.slots[0].id]])
        self.assertFalse(self.trace)


if __name__ == "__main__":
    unittest.main()
