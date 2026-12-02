"""Local route audit for the same exact-path contracts installed in Project."""

import re
import unicodedata
from pathlib import Path

from file_learning.records import parse_object

ROOT = Path(__file__).resolve().parents[1]
ENTRY = ("agent-runtime/core.md", "agent-runtime/router.json")


def document(path):
    return parse_object((ROOT / path).read_bytes(), max_bytes=128 * 1024)


ROUTER = document(ENTRY[1])
MATERIALS = ROUTER["materials"]


def normalized(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def recognize(text, *, active_exercise=False):
    """Check documented phrasing. Project handles semantic paraphrases."""
    hits = []
    for clause in re.split(r"\s+(?:và sau đó|sau đó|và)\s+|[;\n]", normalized(text)):
        matches = [
            (len(example), intent)
            for intent, route in ROUTER["intents"].items()
            for example in route["examples"]
            if clause == normalized(example)
            or clause.startswith((normalized(example) + " ", normalized(example) + "?"))
        ]
        if matches:
            hits.append(max(matches)[1])
    return tuple(dict.fromkeys(hits)) or (("SUBMIT_ANSWERS",) if active_exercise else ())


def material_paths(material, topic=None, item=None, part=None):
    route = MATERIALS[material]
    if "topics" in route:
        selected = topic or route["default"]
        if not re.fullmatch(r"[a-z]+(?:_[a-z]+)*", selected):
            raise ValueError("INVALID_TOPIC")
        return [route["topics"].format(topic=selected)]
    if item:
        pattern = {
            "reading": r"PASSAGE-VOL[0-9]{2}-[0-9]{2}-RD0[1-3]",
            "listening": r"VOL[0-9]{2}",
        }.get(material)
        if not pattern or not re.fullmatch(pattern, item):
            raise ValueError("INVALID_MATERIAL_ID")
        return [route["indexed"].format(id=item)]
    if part is not None and "parts" in route:
        return [route["parts"][part]]
    return route["prompt"]


def plan(intents, *, active_session=False, in_chat_resume=False, topic=None, item=None,
         part=None, skill=None, submitted_ids=(), exercise_id=None, eligible_ids=(), tracked=True):
    """Return ordered paths. File refs are assigned by the caller to the pinned snapshots."""
    intents = [f"PRACTICE_{skill.upper()}" if intent == "START_PRACTICE" and skill
               else ROUTER["aliases"].get(intent, intent) for intent in intents]
    if tracked and not active_session and any(intent in ROUTER["tracked"] for intent in intents):
        intents.insert(0, "START_LEARNING")
    if active_session:
        intents = [intent for intent in intents if intent != "START_LEARNING"]
    instructions, learning, state, answers = list(ENTRY), [], [], []
    for intent in intents:
        route = ROUTER["intents"][intent]
        if contract := route.get("contract"):
            instructions.append(ROUTER["contracts"][contract])
        if "state" in route and not (intent == "RESUME_SESSION" and in_chat_resume):
            state.extend(ROUTER["state"][route["state"]])
        learning.extend(route.get("content", []))
        if material := route.get("material"):
            learning.extend(material_paths(material, topic, item, part))
        if intent == "SUBMIT_ANSWERS" and submitted_ids:
            if rubric := MATERIALS.get(skill, {}).get("rubric"):
                instructions.append(rubric)
            if exercise_id:
                catalog = ROUTER["assessment_catalog"]
                answers.append(catalog)
                keys = document(catalog)
                if key := keys.get(exercise_id):
                    if set(submitted_ids) == set(key["question_ids"]):
                        answers.append(key["path"])
                elif (skill == "listening" and eligible_ids and set(submitted_ids) == set(eligible_ids)
                      and re.fullmatch(r"TEST-IELTS-VOL[0-9]{2}-[0-9]{2}-LIS", exercise_id)):
                    answers.append(keys["listening"]["key_pattern"].format(id=exercise_id))
    return {kind: tuple(dict.fromkeys(paths)) for kind, paths in (
        ("instructions", instructions), ("learning", learning), ("state", state), ("answers", answers),
    )}
