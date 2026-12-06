"""Pure file-learning-policy-v1 reducers. All dates and IDs come from the ledger."""

from copy import deepcopy
from datetime import date, timedelta
from pathlib import Path
from uuid import uuid5

from file_learning.identity import NAMESPACE
from file_learning.records import parse_object

POLICY = parse_object(
    (Path(__file__).parent / "policies/file-learning-policy-v1.json").read_bytes(), max_bytes=8192,
)


def plus(day, days):
    return (date.fromisoformat(day) + timedelta(days=days)).isoformat()


def interval(state):
    rules = POLICY[state["domain"]]
    phase = state["phase"]
    return rules["long_term"][phase - 1] if phase else rules["ordinary"][state["stage"]]


def blank(domain, knowledge_id):
    return {
        "domain": domain, "knowledge_id": knowledge_id, "level": 0, "stage": 0,
        "phase": None, "due": None, "cycle": None, "verification": None,
        "first_assessed_id": None, "first_assessed_date": None, "last_outcome": None,
        "last_assessed_level": None, "last_review_date": None,
        "last_advanced_date": None, "last_extension_date": None,
        "days": {}, "review_count": 0, "streak": [], "defer_until": None,
        "assessment_lapse_count": 0, "decay_lapse_count": 0, "lapse_count": 0,
        "unresolved_lapse": False,
    }


def cycle_for(state, day, event_id):
    return {
        "id": event_id, "due": state["due"], "anchor": max(day, state["due"]),
        "interval": interval(state), "level_at_anchor": state["level"], "applied": 0,
    }


def introduce(prior, event):
    item = event["payload"]
    day = event["local_date"]
    state = deepcopy(prior) if prior is not None else blank(item["domain"], item["knowledge_id"])
    for key in ("domain", "knowledge_id", "knowledge_kind", "canonical_key", "family_id"):
        if key in item and key in state and item[key] != state[key]:
            raise ValueError("KNOWLEDGE_IDENTITY_CONFLICT")
    if "introduced_date" not in state:
        state.update({key: value for key, value in item.items() if key not in ("topics", "skills")})
        state.update(introduced_date=day, source_refs=event["source_refs"])
    state["topics"] = sorted(set(state.get("topics", ())) | set(item["topics"]))
    state["skills"] = sorted(set(state.get("skills", ())) | set(item.get("skills", ())))
    if item["eligibility"] == "targeted" and state["due"] is None:
        state.update(eligibility="targeted", due=plus(day, interval(state)))
        state["cycle"] = cycle_for(state, day, event["observation_id"])
    return state


def review_day(state, day, outcome, event_id, assisted=(), *, counted=True):
    same_day = state["days"].get(day)
    if same_day is None:
        state["days"][day] = same_day = {"first": outcome, "failed": False, "extended": False}
        state["review_count"] += 1
    same_day["failed"] |= outcome == "failed"
    if counted:
        state["metric_assessed"] = True
        same_day["metric_assessed"] = True
    if state["first_assessed_id"] is None:
        state.update(first_assessed_id=event_id, first_assessed_date=day)
    state.update(last_review_date=day, last_outcome=outcome)
    return (state["first_assessed_date"] != day and not same_day["failed"]
            and not same_day["extended"] and same_day["first"] not in assisted)


def shorten(state, day):
    tomorrow = plus(day, 1)
    due = state["due"]
    state["due"] = tomorrow if due is None or due < day else min(due, tomorrow)


def extend(state, day, *, enter=False):
    rules = POLICY[state["domain"]]
    if state["phase"]:
        state["phase"] = min(state["phase"] + 1, len(rules["long_term"]))
    elif enter:
        state.update(phase=1, streak=[])
    elif state["stage"] < len(rules["ordinary"]) - 1:
        state["stage"] += 1
        state["last_advanced_date"] = day
    state.update(due=plus(day, interval(state)), last_extension_date=day)
    state["days"][day]["extended"] = True


def fail(state, day, level):
    state.update(level=level, stage=0, phase=None, streak=[], due=plus(day, 1),
                 verification=None, unresolved_lapse=True)
    state["assessment_lapse_count"] += 1
    state["lapse_count"] += 1


def assess_lexical(prior, event):
    state = deepcopy(prior)
    day, event_id = event["local_date"], event["observation_id"]
    outcome = event["payload"]["outcome"]
    rules = POLICY["lexical"]
    old_level, old_due = state["level"], state["due"]
    was_unscheduled = old_due is None
    advance = review_day(state, day, outcome, event_id, ("assisted",))
    strength = rules["assessment_levels"].get(outcome, 0)
    state["last_assessed_level"] = strength
    if strength >= 2 and state.get("knowledge_kind") == "vocabulary":
        state["ever_learned"] = True
    if outcome == "failed":
        fail(state, day, 0)
    else:
        state["level"] = max(old_level, strength)
        if state["first_assessed_id"] == event_id or was_unscheduled:
            state["due"] = plus(day, 1)
        if outcome != "productive":
            state["streak"] = []
        if outcome == "assisted":
            shorten(state, day)
            if old_level >= 2:
                state["verification"] = "productive" if old_level == 3 else "independent"
        elif outcome == "recalled" and (old_level == 3 or state["phase"]):
            state["verification"] = "productive"
            if advance and not state["phase"] and not was_unscheduled:
                extend(state, day)
        else:
            state.update(verification=None, unresolved_lapse=False)
            if advance and not was_unscheduled:
                if (old_level == 3 and state["stage"] == len(rules["ordinary"]) - 1
                        and not state["phase"] and outcome == "productive"
                        and day >= old_due and day not in state["streak"]):
                    state["streak"].append(day)
                extend(state, day, enter=len(state["streak"]) >= rules["entry_checks"])
    state["cycle"] = cycle_for(state, day, event_id)
    return state


def assess_grammar(prior, event, *, metric=True):
    state = deepcopy(prior)
    day, event_id = event["local_date"], event["observation_id"]
    outcome = event["payload"]["outcome"]
    old_level, old_due = state["level"], state["due"]
    rules = POLICY["grammar"]
    advance = review_day(state, day, outcome, event_id, ("assisted", "guided_application"),
                         counted=metric and outcome != "guided_application")
    if outcome == "failed":
        fail(state, day, max(0, old_level - 1))
        state["last_assessed_level"] = state["level"]
    else:
        strength = rules["assessment_levels"][outcome]
        if (outcome == "independent_use" and event["session_id"] not in state["streak"]
                and len(state["streak"]) < rules["distinct_sessions"]):
            state["streak"].append(event["session_id"])
        if outcome == "independent_use" and len(state["streak"]) == rules["distinct_sessions"]:
            strength += 1
        state.update(level=max(old_level, strength), last_assessed_level=strength)
        if state["first_assessed_id"] == event_id or old_due is None:
            state["due"] = plus(day, 1)
        if strength < old_level:
            state["verification"] = "application"
        elif outcome in ("understood", "independent_use"):
            state.update(verification=None, unresolved_lapse=False)
        if outcome in ("assisted", "guided_application"):
            shorten(state, day)
        can_extend = outcome == "independent_use" or (
            outcome == "understood" and old_level < 4 and not state["phase"]
        )
        if advance and old_due is not None and can_extend:
            enter = (old_level == 4 and state["stage"] == len(rules["ordinary"]) - 1
                     and outcome == "independent_use")
            extend(state, day, enter=enter)
    state["cycle"] = cycle_for(state, day, event_id)
    return state


def record_error(prior, event):
    item = event["payload"]
    state = deepcopy(prior) if prior is not None else blank("error", item["group_id"])
    if prior is None:
        state.update(status="detected", occurrence_count=0, recurrence_count=0,
                     introduced_date=event["local_date"],
                     source_refs=event["source_refs"])
        state.update({key: item[key] for key in ("skill", "classification", "target")})
    elif any(item[key] != state[key] for key in ("skill", "classification", "target")):
        raise ValueError("ERROR_GROUP_IDENTITY_CONFLICT")
    state["occurrence_count"] += 1
    state["last_occurrence_id"] = event["observation_id"]
    state["knowledge_ids"] = sorted(set(state.get("knowledge_ids", ())) | set(item["knowledge_ids"]))
    reopen = state["status"] == "resolved"
    if reopen:
        state["recurrence_count"] += 1
    if reopen or state["status"] == "reopened":
        state["status"] = "reopened"
    else:
        state["status"] = "detected"
    state.update(stage=0, phase=None, streak=[], due=plus(event["local_date"], 1))
    return state


def assess_error(prior, event):
    state = deepcopy(prior)
    day, event_id = event["local_date"], event["observation_id"]
    outcome = event["payload"]["outcome"]
    if outcome not in ("guided_repair", "assisted", "independent_correct", "failed"):
        raise ValueError("INVALID_ERROR_OUTCOME")
    if outcome == "guided_repair":
        if state["status"] in ("detected", "reopened"):
            state["status"] = "corrected"
        return state
    advance = review_day(state, day, outcome, event_id, ("assisted",))
    if outcome == "failed":
        previous = state["status"]
        fail(state, day, 0)
        if previous == "resolved":
            state["status"] = "practising"
        elif previous != "reopened":
            state["status"] = "detected"
    elif outcome == "assisted":
        shorten(state, day)
        state["verification"] = "independent"
    else:
        state.update(verification=None, unresolved_lapse=False)
        if state["status"] == "resolved":
            if advance:
                extend(state, day)
            return state
        if day not in state["streak"]:
            state["streak"].append(day)
        if len(state["streak"]) >= POLICY["error"]["resolution_days"]:
            extend(state, day, enter=True)
            state["status"] = "resolved"
        else:
            if advance:
                extend(state, day)
            state["status"] = "practising"
    return state


def decay(state, *, as_of, installation_id):
    """Produce effective threshold events and a new projection for the current cycle."""
    current = deepcopy(state)
    cycle = current["cycle"]
    if current["domain"] == "error" or not cycle or not current["level"]:
        return current, []
    elapsed = (date.fromisoformat(as_of) - date.fromisoformat(cycle["anchor"])).days
    eligible = min(cycle["level_at_anchor"], elapsed // cycle["interval"])
    events = []
    for ordinal in range(cycle["applied"] + 1, eligible + 1):
        before = {field: current[field] for field in ("level", "stage", "phase", "due")}
        current["level"] -= 1
        if current["phase"] is None:
            current["stage"] = max(0, current["stage"] - 1)
        else:
            current["stage"] = len(POLICY[current["domain"]]["ordinary"]) - 1
        if not current["level"]:
            current["stage"] = 0
        current.update(phase=None, streak=[], verification="independent", unresolved_lapse=True)
        current["decay_lapse_count"] += 1
        current["lapse_count"] += 1
        cycle["applied"] = ordinal
        events.append({
            "observation_id": str(uuid5(NAMESPACE, repr((POLICY["version"], installation_id,
                                  current["domain"], current["knowledge_id"], cycle["id"], ordinal)))),
            "policy_version": POLICY["version"], "kind": "decay",
            "domain": current["domain"], "knowledge_id": current["knowledge_id"],
            "cycle_id": cycle["id"], "ordinal": ordinal,
            "effective_date": plus(cycle["anchor"], ordinal * cycle["interval"]),
            "before": before, "after": {field: current[field] for field in before},
        })
    return current, events


def verification_gate(questions):
    rules = POLICY["verification"]
    if len(questions) != rules["questions"]:
        raise ValueError("INVALID_VERIFICATION_LENGTH")
    correct = [question for question in questions if question["correct"]]
    evidence = [question["assessment_id"] for question in correct]
    if any(item is None for item in evidence) or len(set(evidence)) != len(evidence):
        raise ValueError("INVALID_VERIFICATION_EVIDENCE")
    return tuple(evidence) if len(correct) >= rules["minimum_correct"] else ()
