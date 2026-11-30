"""Feedback scope and evidence transitions. The adapter owns all turn context."""
import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType
from typing import NamedTuple


class Stage(StrEnum):
    PREPARATION = "PREPARATION"
    AWAITING_RESPONSE = "AWAITING_RESPONSE"
    PARTIAL_RESPONSE = "PARTIAL_RESPONSE"
    SUPPORTED_ASSESSMENT = "SUPPORTED_ASSESSMENT"
    FEEDBACK_RELEASED = "FEEDBACK_RELEASED"


class AssessmentMode(StrEnum):
    CLEAR = "CLEAR"
    ACTIVE = "ACTIVE"
    UNVERIFIED = "UNVERIFIED"
    MISMATCH = "MISMATCH"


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
    part: str | None = None
    task_type: str | None = None


@dataclass(frozen=True)
class LearnerTurn:
    """Actual ingress and the exercise active at capture, supplied by the adapter."""

    message: str
    exercise: Exercise | None = None


@dataclass(frozen=True)
class Submission:
    source: str
    responses: Mapping[str, str]
    origin: str = "unknown"  # actual_user, assisted, copied, echo, unknown
    independent_context: bool = False

    def __post_init__(self):
        object.__setattr__(self, "responses", MappingProxyType(dict(self.responses)))


@dataclass(frozen=True)
class ObservedSubmission:
    """An adapter observation of a response in this exact learner turn."""

    turn: LearnerTurn
    response: Submission


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().replace("’", "'").split())


_NUMBERS = r"(?P<numbers>[1-9]\d{0,2}(?:(?:, ?(?:and )?| (?:and|và) )[1-9]\d{0,2}){0,19})"
_VI_REQUEST = r"(?:xin |hãy )?(?:cho (?:tôi|mình|em) (?:xem )?|(?:tôi|mình|em) muốn xem |xem )"
_SOLUTION_REQUESTS = (
    (rf"(?:please,? )?(?:(?:can|could|would|will) you (?:please )?)?"
     rf"(?:show(?: me)?|give me|tell me|i (?:want|would like) to see) (?:the )?"
     rf"(?:correct answers?|solutions?|answers?|answer key) (?:for|to) questions? {_NUMBERS}(?:,? please)?"),
    rf"(?:what(?:'s| is) the answer to) question {_NUMBERS}",
    rf"{_VI_REQUEST}(?:đáp án|lời giải)(?: (?:cho|của))? câu {_NUMBERS}(?: (?:với|nhé))?",
    rf"(?:đáp án|lời giải)(?: (?:cho|của))? câu {_NUMBERS} là gì",
    (r"(?:please )?(?:(?:can|could|would) you )?(?:show(?: me)?|give me) "
     r"(?:all (?:the )?(?:answers|solutions)(?: for this (?:passage|exercise))?"
     r"|the (?:answers|solutions) for (?:all questions|this (?:passage|exercise)))(?:,? please)?"),
    rf"{_VI_REQUEST}(?:tất cả (?:đáp án|lời giải)|(?:đáp án|lời giải) (?:cho )?cả bài này)(?: (?:với|nhé))?",
)


def solution_request(message):
    """Return question numbers, () for the whole exercise, or None if unclear."""
    text = normalize(message).rstrip(".!?")
    # shortcut: full-clause bilingual forms only, clarify unsupported phrasing and scope.
    for pattern in _SOLUTION_REQUESTS:
        match = re.fullmatch(pattern, text)
        if match:
            return tuple(map(int, re.findall(r"\d+", match.groupdict().get("numbers", ""))))
    return None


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
