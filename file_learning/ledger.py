"""Replay immutable observations and explicit amendments into current projections."""

from collections import defaultdict
from uuid import uuid5

from file_learning.identity import NAMESPACE, lexical_id, validate_lexical_key
from file_learning.records import canonical, validate_observation
from file_learning.srs import (
    assess_error,
    assess_grammar,
    assess_lexical,
    decay,
    introduce,
    record_error,
    verification_gate,
)


def error_group_id(skill, classification, target):
    return str(uuid5(NAMESPACE, canonical(["error", skill, classification, target]).decode()))


def identity(event):
    payload = event["payload"]
    kind = event["kind"]
    if kind in ("introduction", "encounter", "defer"):
        return payload["domain"], payload["knowledge_id"]
    if kind in ("lexical_assessment", "grammar_assessment"):
        return kind.split("_", 1)[0], payload["knowledge_id"]
    if kind in ("error_occurrence", "error_assessment"):
        return "error", payload["group_id"]
    return None


def effective_records(records):
    """Validate a sequence and substitute authorized corrections in original order."""
    originals, amendments, ids = {}, {}, set()
    for event in records:
        observation_id = event["observation_id"]
        if observation_id in ids:
            raise ValueError("DUPLICATE_OBSERVATION")
        ids.add(observation_id)
        if event["kind"] == "decay":
            originals[observation_id] = event
            continue
        validate_observation(event)
        if event["kind"] != "correction":
            originals[observation_id] = event
            continue
        payload = event["payload"]
        target = payload["target_id"]
        old = originals.get(target)
        if old is None or old["kind"] == "decay":
            raise ValueError("CORRECTION_TARGET_UNSUPPORTED")
        new = {**old, "payload": payload["replacement"]}
        validate_observation(new)
        if identity(new) != identity(old):
            raise ValueError("CORRECTION_IDENTITY_CONFLICT")
        amendments[target] = new
    return [amendments.get(obs, row) for obs, row in originals.items()]


def verified_targets(records):
    """Separate self-claim verification questions from ordinary assessments."""
    by_id = {row["observation_id"]: row for row in records}
    attempts, admitted, tested = set(), set(), set()
    for row in records:
        if row["kind"] != "verification":
            continue
        questions = row["payload"]["questions"]
        admitted.update(verification_gate(questions))
        for question in questions:
            obs = question["assessment_id"]
            if obs is None:
                continue
            attempt = by_id.get(obs)
            if (obs in attempts or attempt is None or attempt["kind"] != "lexical_assessment"
                    or attempt["session_id"] != row["session_id"]
                    or attempt["payload"]["knowledge_id"] != question["knowledge_id"]
                    or (attempt["payload"]["outcome"] != "failed") != question["correct"]):
                raise ValueError("VERIFICATION_EVIDENCE_MISMATCH")
            attempts.add(obs)
            if question["correct"]:
                tested.add(obs)
    return tested - admitted


def apply_event(states, event, installation_id, *, imported=None):
    kind = event["kind"]
    if kind == "decay":
        key = event["domain"], event["knowledge_id"]
        state, generated = decay(states[key], as_of=event["effective_date"], installation_id=installation_id)
        projection = {field: event[field] for field in generated[0]} if generated else None
        if len(generated) != 1 or projection != generated[0]:
            raise ValueError("DECAY_EVENT_MISMATCH")
        states[key] = state
        return
    key = identity(event)
    if kind == "encounter":
        # Exposure is history only. It must not create or activate an SRS projection.
        return
    item = event["payload"]
    prior = states.get(key)
    if kind == "introduction":
        if item["domain"] == "lexical":
            validate_lexical_key(item["expression"], item["canonical_key"])
            expected = lexical_id(item["knowledge_kind"], item["canonical_key"], imported)
            if key[1] != expected:
                raise ValueError("LEXICAL_ID_MISMATCH")
        states[key] = introduce(prior, event)
        return
    if kind == "error_occurrence":
        if key[1] != error_group_id(item["skill"], item["classification"], item["target"]):
            raise ValueError("ERROR_GROUP_ID_MISMATCH")
        states[key] = record_error(prior, event)
        return
    if key is None:
        return
    if prior is None:
        raise ValueError("UNKNOWN_KNOWLEDGE_ID")
    if kind == "defer":
        states[key] = {**prior, "defer_until": item["until"]}
    if kind == "lexical_assessment":
        states[key] = assess_lexical(prior, event)
    if kind == "grammar_assessment":
        states[key] = assess_grammar(prior, event)
    if kind == "error_assessment":
        states[key] = assess_error(prior, event)
        if (grammar_id := item.get("linked_grammar_id")) and item["outcome"] == "independent_correct":
            grammar = "grammar", grammar_id
            if grammar not in states:
                raise ValueError("UNKNOWN_LINKED_GRAMMAR")
            states[grammar] = assess_grammar(states[grammar], {
                **event, "payload": {**item, "outcome": "independent_use"},
            }, metric=False)


def replay(records, installation_id, *, baseline=None, imported=None, observe=None):
    """Use committed ordering. Dates may repeat after civil timezone changes."""
    effective = effective_records(records)
    restricted = verified_targets(effective)
    states = dict(baseline or {})
    observations = {}
    timelines = defaultdict(list)
    for row in effective:
        identifier = row["observation_id"]
        if row["kind"] == "error_assessment" and (occurrence := row["payload"].get("occurrence_id")):
            linked = observations.get(occurrence)
            if (linked is None or linked["kind"] != "error_occurrence"
                    or identity(linked) != identity(row)):
                raise ValueError("INVALID_OCCURRENCE_LINK")
        target = ((row["domain"], row["knowledge_id"]) if row["kind"] == "decay" else identity(row))
        before = states.get(target)
        if identifier not in restricted:
            apply_event(states, row, installation_id, imported=imported)
        if observe is not None:
            observe(row, before, states.get(target))
        if target:
            timelines[target].append(identifier)
        observations[identifier] = row
    return states, effective, dict(timelines)
