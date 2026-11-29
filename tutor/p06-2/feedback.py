"""Feedback scope and evidence transitions. The adapter owns all turn context."""
from dataclasses import dataclass
from enum import StrEnum
from typing import NamedTuple

from routing import normalize


class Stage(StrEnum):
    PREPARATION = "PREPARATION"
    AWAITING_RESPONSE = "AWAITING_RESPONSE"
    PARTIAL_RESPONSE = "PARTIAL_RESPONSE"
    SUPPORTED_ASSESSMENT = "SUPPORTED_ASSESSMENT"
    FEEDBACK_RELEASED = "FEEDBACK_RELEASED"


class Slot(NamedTuple):
    id: str
    target: str | None = None
    taught: bool = False
    number: int | None = None
    question: str | None = None


@dataclass(frozen=True)
class Exercise:
    source: str
    skill: str
    slots: tuple[Slot, ...]
    medium: str = "text"
    task_evidence: bool = False
    private_projection: bool = False
    recall: bool = False


@dataclass(frozen=True)
class Submission:
    source: str
    responses: dict
    origin: str = "unknown"  # actual_user, assisted, copied, echo, unknown
    independent_context: bool = False


def recall_prompt(slot, cue, *, private_projection=False):
    if not private_projection or not slot.taught or not slot.target or not cue.strip():
        return {"status": "RECALL_UNAVAILABLE", "stage": Stage.PREPARATION}
    if normalize(slot.target) in normalize(cue):
        return {"status": "RECALL_UNAVAILABLE", "stage": Stage.PREPARATION}
    return {"status": "AWAITING_RESPONSE", "stage": Stage.AWAITING_RESPONSE, "prompt": cue}


def transition(exercise, submission=None, *, requested=(), pairs=()):
    if exercise is None:
        return {"status": "EXACT_EXERCISE_REQUIRED", "stage": Stage.PREPARATION}
    slots = {slot.id: slot for slot in exercise.slots}
    if len(slots) != len(exercise.slots) or not slots:
        return {"status": "EXACT_EXERCISE_REQUIRED", "stage": Stage.PREPARATION}
    if not exercise.private_projection and exercise.recall:
        return {"status": "RECALL_UNAVAILABLE", "stage": Stage.PREPARATION}
    if set(requested) - slots.keys():
        return {"status": "SCOPE_MISMATCH", "stage": Stage.AWAITING_RESPONSE}
    attempted = set()
    strength = "unassessed"
    if submission is not None:
        if submission.source != exercise.source or submission.responses.keys() - slots.keys():
            return {"status": "SCOPE_MISMATCH", "stage": Stage.AWAITING_RESPONSE}
        attempted = {key for key, text in submission.responses.items() if isinstance(text, str) and text.strip()}
        if attempted and submission.origin not in {"actual_user", "assisted", "copied", "echo"}:
            return {"status": "ACTUAL_RESPONSE_REQUIRED", "stage": Stage.AWAITING_RESPONSE}
        if attempted:
            strength = ("independent_candidate" if submission.origin == "actual_user" and submission.independent_context
                        else "assisted" if submission.origin == "assisted" else "practice_only")
    explicitly_requested = set(requested)
    eligible = attempted | explicitly_requested
    solutions = set(eligible)
    for pair in map(set, pairs):
        if not (pair <= attempted or pair <= explicitly_requested):
            solutions -= pair
    stage = (Stage.PARTIAL_RESPONSE if 0 < len(attempted) < len(slots)
             else Stage.SUPPORTED_ASSESSMENT if attempted else Stage.AWAITING_RESPONSE)
    return {
        "status": "ELIGIBLE" if eligible else "ACTUAL_RESPONSE_REQUIRED", "stage": stage,
        "attempted": sorted(attempted), "eligible": sorted(eligible),
        "solution_scope": sorted(solutions), "observation": strength,
        "grading": "qualitative" if attempted else "unassessed",
        "unavailable_dimensions": unavailable(exercise),
        "verified_accuracy": None, "official_band": None, "estimated_band": None,
    }


def unavailable(exercise):
    limits = ["OFFICIAL_BAND", "VERIFIED_ACCURACY", "AUTOMATIC_GRADING"]
    if exercise.skill == "writing":
        limits.append("ESTIMATED_BAND")
        if not exercise.task_evidence:
            limits.append("TASK_OR_FIGURE_COVERAGE")
    if exercise.skill == "speaking":
        limits += ["ESTIMATED_BAND", "ACOUSTIC_DIMENSIONS"]
    if exercise.skill == "listening" and exercise.medium != "audio":
        limits.append("AUDIO_BASED_ASSESSMENT")
    return limits
