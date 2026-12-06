import json
import unittest
from pathlib import Path

from file_learning.srs import (
    assess_error,
    assess_grammar,
    assess_lexical,
    blank,
    cycle_for,
    decay,
    introduce,
    plus,
    record_error,
    verification_gate,
)

_DOCS_VECTORS = Path(__file__).resolve().parents[1] / "docs/learner-state/file-based/srs/SRS_TEST_CASES.json"
VECTORS = _DOCS_VECTORS if _DOCS_VECTORS.is_file() else Path(__file__).resolve().parent / "policies/SRS_TEST_CASES.json"
DAY = "2026-12-02"


def event(outcome=None, day=DAY, session="s3", identifier="new", **payload):
    if outcome:
        payload["outcome"] = outcome
    return {"local_date": day, "session_id": session, "observation_id": identifier,
            "source_refs": [], "payload": payload}


def prior(domain, **values):
    return {
        **blank(domain, "k"), "first_assessed_id": "old", "first_assessed_date": "2026-01-01",
        "due": DAY, **values,
    }


def lexical_vector(vector, data):
    day = data.get("date", DAY)
    mode = data["event"]
    if vector in ("L01", "L02"):
        state = introduce(None, event(day=day, domain="lexical", knowledge_id="k",
                                      eligibility="targeted" if vector == "L01" else "supplementary",
                                      topics=[]))
        return {**state, "scheduled": state["due"] is not None}
    if mode == "first_productive":
        state = blank("lexical", "k")
        mode = "productive"
    else:
        state = prior("lexical", level=data["level"], stage=data.get("stage", 5),
                      due=data.get("due", DAY), phase=data.get("mastered_phase"))
    if data.get("first_outcome_today"):
        state["days"][day] = {"first": data["first_outcome_today"], "failed": False, "extended": False}
    if data.get("entry_streak"):
        state["streak"] = ["2026-11-02"]
    result = assess_lexical(state, event(mode, day))
    return {
        **result, "mastered_phase": result["phase"], "verification": bool(result["verification"]),
        "advance": result["stage"] > state["stage"], "extend": result["due"] != state["due"],
        "assessment_lapse_delta": result["assessment_lapse_count"] - state["assessment_lapse_count"],
    }


def decay_vector(vector, data):
    if vector == "D04":
        before = prior("lexical", level=data["level"], stage=data["stage"], due="2026-01-01")
        before["cycle"] = cycle_for(before, "2026-01-01", "old")
        after = assess_lexical(before, event(data["event"]))
        committed, _ = decay(after, as_of=DAY, installation_id="i")
        return {**committed, "decay_lapse_delta": committed["decay_lapse_count"]}
    if vector == "D05":
        before = prior("lexical", level=1, due="2026-01-01")
        before["cycle"] = cycle_for(before, "2026-01-01", data["cycle_id"])
        day = "2026-01-02"
        state, first = decay(before, as_of=day, installation_id="i")
        assert first[0]["ordinal"] == data["ordinal"]
        assert data["already_committed"]
        _, repeated = decay(state, as_of=day, installation_id="i")
        return {"new_decay_events": len(repeated)}
    anchor = data.get("anchor", "2026-01-01")
    before = prior("lexical", level=data["level"], stage=data.get("stage", 5),
                   phase=data.get("mastered_phase"), due=anchor)
    before["cycle"] = cycle_for(before, anchor, "old")
    assert before["cycle"]["interval"] == data["interval"]
    assert before["cycle"]["applied"] == data["applied"]
    day = data.get("as_of") or plus(anchor, data["overdue_days"])
    after, committed = decay(before, as_of=day, installation_id="i")
    return {**after, "mastered_phase": after["phase"], "decay_lapse_delta": len(committed),
            "assessment_lapse_delta": after["assessment_lapse_count"]}


def grammar_vector(data):
    before = prior("grammar", level=data["g_level"], stage=data.get("stage", 0),
                   streak=data.get("successful_sessions", []))
    mode = "independent_use" if data["event"] == "independent_correct" else data["event"]
    after = assess_grammar(before, event(mode, data.get("date", DAY), data.get("session", "s3")))
    return {**after, "g_level": after["level"]}


def error_vector(vector, data):
    before = prior("error", status=data["status"], streak=data.get("success_days", []),
                   recurrence_count=0, occurrence_count=1,
                   skill="writing", classification="agreement", target="verb",
                   phase=1 if data["status"] == "resolved" else None)
    if vector == "E03":
        after = record_error(before, event(group_id="k", skill="writing", classification="agreement",
                                           target="verb", knowledge_ids=[]))
    elif vector == "E04":
        after, events = decay(before, as_of=plus(DAY, data["overdue_days"]), installation_id="i")
        assert not events
        after["verification"] = after["due"] < plus(DAY, data["overdue_days"])
    else:
        after = assess_error(before, event(data["event"], data.get("date", DAY)))
    return {**after, "resolved_phase": after["phase"], "recurrence_delta": after["recurrence_count"]}


class SRSTests(unittest.TestCase):
    def test_frozen_srs_vectors(self):
        cases = json.loads(VECTORS.read_bytes())["cases"]
        executed = set()
        for case in cases:
            key, data, expected = case["id"], case["input"], case["expected"]
            with self.subTest(vector=key):
                if key.startswith("L"):
                    result = lexical_vector(key, data)
                elif key.startswith("D"):
                    result = decay_vector(key, data)
                elif key.startswith("G"):
                    result = grammar_vector(data)
                elif key.startswith("E"):
                    result = error_vector(key, data)
                elif key == "V01":
                    from file_learning.ledger import apply_event

                    before = prior("lexical")
                    states = {("lexical", "k"): before}
                    apply_event(states, {**event(domain="lexical", knowledge_id="k", mode=data["event"]),
                                         "kind": "encounter"}, "i")
                    after = states["lexical", "k"]
                    result = {"assessment": after["review_count"] != before["review_count"],
                              "lapse_delta": after["lapse_count"] - before["lapse_count"]}
                elif key == "V02":
                    results = verification_gate([
                        {"assessment_id": str(i), "correct": correct}
                        for i, correct in enumerate(data["target_results"])
                    ])
                    result = {"test_gate": bool(results), "credit_wrong": "4" in results}
                else:
                    continue
                self.assertEqual({field: result[field] for field in expected}, expected)
                executed.add(key)
        self.assertEqual(len(executed), 23)

    def test_date_membership_survives_return_to_a_prior_local_date(self):
        item = prior("lexical", level=2)
        one = assess_lexical(item, event("recalled"))
        two = assess_lexical(one, event("recalled", "2026-12-03", identifier="second"))
        three = assess_lexical(two, event("productive", DAY, identifier="third"))
        self.assertEqual((three["review_count"], three["stage"], three["level"]), (2, 2, 3))
        self.assertEqual(three["due"], two["due"])

    def test_failure_counter_and_followup_recall_same_day(self):
        item = assess_lexical(prior("lexical", level=3, stage=5), event("failed"))
        after = assess_lexical(item, event("recalled", identifier="later"))
        self.assertEqual((after["level"], after["stage"], after["lapse_count"]), (2, 0, 1))

    def test_grammar_session_streak_and_separate_decay(self):
        item = prior("grammar", level=3, stage=5, streak=["s1", "s2"])
        stable = assess_grammar(item, event("independent_use"))
        self.assertEqual((stable["level"], stable["phase"]), (4, None))
        long_term = assess_grammar(stable, event("independent_use", "2026-12-03", identifier="next"))
        self.assertEqual(long_term["phase"], 1)
        check = assess_grammar(long_term, event("assisted", "2026-12-04", identifier="mcq"))
        self.assertEqual((check["level"], check["phase"], check["verification"]), (4, 1, "application"))
        did_decay, events = decay(check, as_of=plus(check["due"], 90), installation_id="i")
        self.assertEqual((did_decay["level"], did_decay["phase"], did_decay["stage"]), (3, None, 5))
        self.assertEqual(len(events), 1)

    def test_error_assessments_are_not_invented_recursions(self):
        before = prior("error", status="resolved", phase=1, recurrence_count=4)
        result = assess_error(before, event("failed"))
        self.assertEqual((result["phase"], result["stage"], result["recurrence_count"]), (None, 0, 4))
