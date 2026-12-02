"""Isolated, read-only dispatch for tutor-routing-v1."""
import json
import re
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from feedback import (
    AssessmentMode,
    Exercise,
    LearnerTurn,
    ObservedSubmission,
    Stage,
    normalize,
    solution_request,
)
from retrieval import Query, ReadFailure, contract, date_window, same_snapshot

REGISTRY = json.loads(Path(__file__).with_name("intent-registry.v1.json").read_text())
INTENTS = REGISTRY["intents"]
PROPOSALS = {key for key, item in INTENTS.items() if item["route"] == "proposal"}
SAVE_ACTIONS = {"SAVE_PROGRESS", "END_SESSION", "PAUSE_SESSION", "END_WITHOUT_SAVE", "CONFIGURE_AUTO_SAVE"}
FEEDBACK = {"SUBMIT_ANSWERS", "ASSESS_RESPONSE", "REQUEST_SOLUTIONS"}
RETRIEVAL_ROUTES = {"session", "read", "corpus", "evidence"}
VOCAB_DAYS = {"REVIEW_TODAY_VOCABULARY": "today", "REVIEW_YESTERDAY_VOCABULARY": "yesterday"}
SKILLS = {"reading", "listening", "writing", "speaking"}
SESSION_FIELDS = ("skill", "source_ref_id")
ACTIVITIES = {"introductions", "encounters", "assessments", "source_links"}

for value in INTENTS.values():
    if not set(value.get("operations", ())) <= set(contract.OPERATIONS):
        raise ValueError("unknown P06.1 operation")


@dataclass(frozen=True)
class Intent:
    name: str
    scope: dict = field(default_factory=dict)


@dataclass(frozen=True)
class SessionRef:
    """Adapter-owned context. A model proposal cannot supply or replace it."""
    session_id: str
    skill: str
    topic_id: str | None = None
    source_ref_id: str | None = None
    unsaved: bool = False
    unit_key: str | None = None


@dataclass(frozen=True)
class Context:
    active_task: Intent | None = None
    current: SessionRef | None = None
    recent: SessionRef | None = None
    topics: dict = field(default_factory=dict)  # verified (session UUID, session revision) -> topic
    local_date: str | None = None
    now: datetime | None = None  # trusted adapter capture for date-window defaults
    actual_turn: bool = True  # false for quoted/example material supplied as its own input
    default: Intent = field(default_factory=lambda: Intent("LEARN_VOCABULARY"))
    assessment: Exercise | AssessmentMode | None = None
    current_errors_available: bool = False  # actual current-chat errors, supplied by the adapter
    current_vocabulary_available: bool = False  # actual current-chat lexical observations


def _assessment_mode(context, turn):
    if not isinstance(turn, LearnerTurn) or not context.actual_turn:
        return AssessmentMode.UNVERIFIED
    expected = context.assessment
    if expected is AssessmentMode.CLEAR:
        return AssessmentMode.CLEAR if turn.exercise is None else AssessmentMode.MISMATCH
    if isinstance(expected, Exercise):
        return AssessmentMode.ACTIVE if expected is turn.exercise else AssessmentMode.MISMATCH
    if expected is None and isinstance(turn.exercise, Exercise):
        return AssessmentMode.ACTIVE
    return AssessmentMode.UNVERIFIED


def normalized_topic(text):
    return REGISTRY["topic_aliases"].get(text, text.replace(" ", "_"))


def action(text):
    text = text.rstrip(".!")
    scope = {}
    scoped = re.fullmatch(r"(.*?)(?: (?:for|cho) )?(reading|listening|writing|speaking) session(.*)", text)
    if scoped:
        text = scoped[1].rstrip() + " session" + scoped[3]
        scope["skill"] = scoped[2]
    exact = re.fullmatch(r"(.*?) ([a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12})", text)
    if exact:
        text = exact[1]
        scope["session_id"] = exact[2]
    for name in SAVE_ACTIONS:
        if any(re.fullmatch(pattern, text) for pattern in INTENTS[name]["action"]):
            if name == "CONFIGURE_AUTO_SAVE" and not scope:
                return Intent(name, {"enabled": text.startswith(("enable", "turn on", "bật", "hãy bật",
                                                                 "please enable", "please turn on"))})
            if name != "CONFIGURE_AUTO_SAVE":
                return Intent(name, scope)
    return None


def _in_text(alias, text):
    return re.search(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", text)


def classify(message, proposal=None, *, actual_turn=True):
    """Finite bilingual fallback. Semantic classification supplies a separate candidate."""
    text = normalize(message)
    example = re.match(r"""^(?:["'`“‘«>]|(?:if|suppose|hypothetically|for example|what if|how (?:do|would) i (?:say|ask)|what does|nếu|giả sử|ví dụ|cụm từ)\b)""", text)
    if not actual_turn or example:
        return Intent("DISCUSSION")
    direct_action = action(text)
    if direct_action:
        return direct_action
    if (numbers := solution_request(text)) is not None:
        return Intent("REQUEST_SOLUTIONS", {"item_numbers": numbers} if numbers else {})

    scope = {}
    for skill, alias in (("reading", "đọc"), ("listening", "nghe"), ("writing", "viết"), ("speaking", "nói")):
        if _in_text(skill, text) or _in_text(alias, text):
            scope.setdefault("skill", skill)
    for selector, pattern in {
        "volume": r"\bvol(?:ume)?\s*(\d{1,2})\b", "test": r"\btest\s*(\d{1,2})\b",
        "passage": r"\bpassage\s*(\d{1,2})\b", "section": r"\b(?:section|phần)\s*(\d{1,2})\b",
    }.items():
        match = re.search(pattern, text)
        if match:
            scope[selector] = f"VOL{int(match[1]):02}" if selector == "volume" else int(match[1])
    match = re.search(r"\b(task|part)\s*([1-4])\b", text)
    if match:
        if scope.get("skill") == "listening" and match[1] == "part":
            scope["section"] = int(match[2])
        else:
            scope["part"] = f"{match[1]}-{match[2]}"
    match = re.search(r"\b(ivu-60|ivu-65|evu-b2|evu-adv|eci-int|eci-adv|avu|nb-para)(?:[- ]u(?:nit)?\s*)(\d{1,3})\b", text)
    unit = {"unit_key": f"{match[1].upper()}-U{int(match[2]):03}"} if match else {}
    uid = re.search(r"(?<![\w-])([a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12})(?![\w-])", text)
    item = re.search(r"\b((?:wr|sp)-[a-z0-9]+(?:-[a-z0-9]+)*-\d{3}|passage-[a-z0-9]+-\d{2}-rd\d{2}|passage-auth-rd01)\b", text)
    hits = [(len(alias), name, match.end()) for name, definition in INTENTS.items()
            for alias in definition.get("aliases", ()) if (match := _in_text(alias, text))]
    evidence_hits = [hit for hit in hits if INTENTS[hit[1]]["route"] == "evidence"]
    fallback = max(evidence_hits or hits, default=(0, None, 0))
    name = fallback[1]
    if unit and name in {None, "LEARN_TEXTBOOK_UNIT", "LEARN_VOCABULARY"}:
        name = "LEARN_TEXTBOOK_UNIT"
    if name is None and item and item[1].startswith("passage-"):
        scope.setdefault("skill", "reading")
    if name is None and scope.get("skill") in SKILLS and (len(scope) > 1 or item):
        name = "START_PRACTICE"
    if name is None and re.search(r"\b(?:nên học gì|what should i study|what next)\b", text):
        return Intent("DEFAULT")
    if proposal is not None and proposal.name in PROPOSALS and name is None:
        return Intent("CONFIRM_ACTION")
    if proposal is not None and proposal.name in INTENTS and proposal.name not in PROPOSALS and name in {None, proposal.name}:
        name = proposal.name
        if INTENTS[name]["route"] != "feedback":
            scope = proposal.scope | scope
    if name is None:
        return Intent("UNKNOWN")
    if name == "LEARN_TOPIC" and "topic_id" not in scope and fallback[0]:
        label = text[fallback[2]:].strip(" .!?")
        if label:
            scope["topic_id"] = normalized_topic(label)
    if INTENTS[name]["route"] == "session":
        match = re.search(r"\b(?:chủ đề|topic) (.+?)[.!?]*$", text)
        if match:
            scope["topic_id"] = normalized_topic(match[1])
    if name == "REVIEW_SESSION_VOCABULARY" and re.search(r"\b(?:gần nhất|vừa học|most recent|last session)\b", text):
        name = "REVIEW_RECENT_SESSION"
    if name == "REVIEW_RECENT_SESSION" and re.search(r"\b(?:từ|words|vocabulary)\b", text):
        scope["activity"] = "all"
    if name in VOCAB_DAYS and re.search(r"\b(?:từ mới|new words|first introductions)\b", text):
        scope["activity"] = "introductions"
    if INTENTS[name]["route"] == "session":
        scope |= unit
        if uid:
            scope["session_id"] = uid[1]
    if name == "LEARN_TEXTBOOK_UNIT":
        scope |= unit
    if name == "START_PRACTICE":
        if item:
            scope["item_id"] = item[1].upper()
        numbers = re.search(r"\b(?:questions?|câu)\s+(\d{1,3}(?:(?:, | and | và )\d{1,3})*)", text)
        if numbers:
            scope["item_numbers"] = tuple(int(value) for value in re.findall(r"\d+", numbers[1]))
    if name == "REVIEW_ERRORS":
        if uid:
            scope["group_id"] = uid[1]
            scope["mode"] = "history"
        elif re.search(r"\b(?:recurring|lặp lại)\b", text):
            scope["mode"] = "recurring"
    if name == "START_PRACTICE" and scope.get("skill") == "speaking":
        match = re.search(r"\b(?:about|chủ đề) (.+?)[.!?]*$", text)
        if match:
            scope["topic_id"] = normalize(match[1]).replace(" ", "_")
    if uid and name == "CHECK_SYNC":
        scope["event_id"] = uid[1]
    return Intent(name, scope)


def _filters(scope, names):
    return {key: scope[key] for key in names if key in scope}


def _matches(ref, scope):
    return ref is not None and all(getattr(ref, key) == scope[key] for key in
                                   (*SESSION_FIELDS, "topic_id", "session_id", "unit_key") if key in scope)


def _session_topic(context, row):
    for ref in (context.current, context.recent):
        if ref and ref.session_id == row["session_id"] and not ref.unsaved and ref.topic_id:
            return ref.topic_id
    return context.topics.get((row["session_id"], row["revision"]))


def _selection(reader, intent, context, turn=None):
    if _assessment_mode(context, turn) is not AssessmentMode.CLEAR:
        raise ReadFailure("ASSESSMENT_CONTEXT_REQUIRED")
    scope = intent.scope
    name = intent.name
    filters = _filters(scope, SESSION_FIELDS)
    target = scope.get("session_id")
    ref = context.recent if name == "REVIEW_RECENT_SESSION" else context.current
    # Explicit selectors control discovery. An exact matching context is enough when no ID was supplied.
    if target is None and _matches(ref, scope):
        if ref.unsaved:
            return {"status": "CURRENT_UNSAVED", "session_id": ref.session_id}
        target = ref.session_id
    if target and _matches(context.current, scope | {"session_id": target}) and context.current.unsaved:
        return {"status": "CURRENT_UNSAVED", "session_id": target}
    if name == "REVIEW_RECENT_SESSION" and target is None:
        return {"status": "REFERENCED_SESSION_REQUIRED"}
    candidates = None
    operation = "get_session_summary"
    if target is None:
        candidates = reader.first(Query.build("get_my_sessions", filters | {
            "status": "candidates" if name == "RESUME" else "all",
        }, 10))
        rows = candidates.data["records"]
        topic = scope.get("topic_id")
        scoped = [row for row in rows if ("unit_key" not in scope or row["unit_key"] == scope["unit_key"])]
        if topic:
            if any(_session_topic(context, row) is None for row in scoped):
                return {"status": "TOPIC_SCOPE_UNAVAILABLE", "incomplete": candidates.data["has_more"]}
            scoped = [row for row in scoped if _session_topic(context, row) == topic]
        if len(scoped) > 1 or candidates.data["has_more"]:
            fields = ("session_id", "skill", "source_ref_id", "unit_key", "status", "current_item",
                      "next_action", "local_date", "opened_at", "closed_at", "revision")
            return {"status": "SELECT_SESSION", "choices": [
                _filters(row, fields) | {"topic_id": _session_topic(context, row)} for row in scoped
            ], "incomplete": candidates.data["has_more"], "candidate_page": candidates}
        if not scoped:
            return {"status": "NO_MATCHING_SESSION"}
        target = scoped[0]["session_id"]
    summary = reader.first(Query.build(operation, filters | {"session_id": target}))
    same_snapshot([candidates, summary] if candidates else [summary])
    if not summary.data["records"]:
        return {"status": "NO_MATCHING_SESSION"}
    row = summary.data["records"][0]
    if any(row[field] != value for field, value in filters.items()):
        raise ReadFailure("SESSION_SCOPE_MISMATCH")
    if "topic_id" in scope and _session_topic(context, row) != scope["topic_id"]:
        return {"status": "TOPIC_SCOPE_UNAVAILABLE"}
    if "unit_key" in scope and row["unit_key"] != scope["unit_key"]:
        return {"status": "NO_MATCHING_SESSION"}
    status = {"active": "ACTIVE_CHECKPOINT", "paused": "PAUSED_CHECKPOINT",
              "closed": "CLOSED_CHECKPOINT"}.get(row["status"], "UNKNOWN_LEGACY_CHECKPOINT")
    if name == "RESUME" and status == "CLOSED_CHECKPOINT":
        status = "CLOSED_CONTINUATION_DEFERRED" if row["current_item"] else "CLOSED_COMPLETE"
    return {"status": status, "session_id": target, "checkpoint": summary}


def _vocabulary(reader, scope, *, mode=None, period=None, session_id=None):
    if mode is not AssessmentMode.CLEAR:
        raise ReadFailure("ASSESSMENT_CONTEXT_REQUIRED")
    filters = _filters(scope, ("source_ref_id", "entry_keys"))
    operation = "list_studied_items" if "entry_keys" in filters else "get_recent_vocabulary"
    if operation == "list_studied_items":
        filters["kind"] = "vocabulary"
    activity = scope.get("activity", "all")
    activities = ("introductions", "encounters", "assessments") if activity == "all" else (activity,)
    if not set(activities) <= ACTIVITIES:
        raise ReadFailure("INVALID_SCOPE")
    if period:
        return reader.daily(period, activities, filters, operation)
    pages = [reader.first(Query.build(operation, filters | {"session_id": session_id, "activity": entry}, 10))
             for entry in activities]
    same_snapshot(pages)
    return pages


def _read_queries(intent, context):
    name, scope = intent.name, intent.scope
    if name == "REVIEW_DUE_VOCABULARY":
        return [Query.build("get_due_reviews", _filters(scope, ("as_of", "overdue_only")), 10)]
    if name == "REVIEW_FREQUENTLY_FORGOTTEN":
        return [Query.build("get_frequently_forgotten_items", date_window(
            _filters(scope, ("from", "to")), context.local_date, 30), 10)]
    if name == "REVIEW_ERRORS":
        mode = scope.get("mode", "open")
        operation = {"open": "get_open_errors", "history": "get_error_history",
                     "recurring": "get_recurring_errors"}.get(mode)
        if operation is None or ("group_id" in scope and mode != "history"):
            raise ReadFailure("INVALID_SCOPE")
        filters = _filters(scope, (*SESSION_FIELDS, "session_id", "from", "to", "group_id"))
        if mode == "recurring":
            filters = date_window(filters, context.local_date, 30)
        return [Query.build(operation, filters, 10)]
    if name == "CHECK_SYNC":
        return [Query.build("get_event_receipt", {"event_id": scope["event_id"]})] if "event_id" in scope else [
            Query.build("get_my_profile")]
    mode = scope.get("mode", "summary")
    if mode == "summary":
        return [Query.build("get_progress_summary", date_window(
            _filters(scope, ("from", "to", "grain")), context.local_date, 30), 10)]
    if mode == "curriculum":
        return [Query.build("get_learning_roadmap", _filters(scope, ("section", "track_id", "topic_id")), 10)]
    if mode == "practice":
        filters = _filters(scope, ("attempt_id", *SESSION_FIELDS, "scope", "from", "to", "session_id", "attempt_type"))
        if not {"attempt_id", "session_id"} & filters.keys():
            filters = date_window(filters, context.local_date, 30)
        return [Query.build("get_attempt_history", filters, 10)]
    if mode == "items":
        return [Query.build("get_item_state", _filters(scope, ("entry_keys",)))]
    if mode == "profile":
        return [Query.build("get_my_profile")]
    raise ReadFailure("INVALID_SCOPE")


def _propose(reader, intent, context, turn=None):
    name = intent.name
    if (not isinstance(turn, LearnerTurn) or not context.actual_turn or name not in SAVE_ACTIONS
            or action(normalize(turn.message)) != intent):
        return {"status": "CONFIRM_ACTION"}
    proposal = {"action": name, "authorized": False, "persisted": False}
    if name == "CONFIGURE_AUTO_SAVE":
        return {"status": "PROPOSAL_ONLY", "proposal": proposal | {"enabled": intent.scope["enabled"]}}
    if _assessment_mode(context, turn) is not AssessmentMode.CLEAR:
        status = "END_WITHOUT_SAVE_PENDING" if name == "END_WITHOUT_SAVE" else "PROPOSAL_DEFERRED"
        return {"status": status, "proposal": proposal | {"pending": ["ASSESSMENT_BOUNDARY_RESOLUTION"]}}
    if name == "END_WITHOUT_SAVE":
        if intent.scope and not _matches(context.current, intent.scope):
            return {"status": "EXACT_CURRENT_SESSION_REQUIRED"}
        return {"status": "ENDED_WITHOUT_SAVE", "proposal": proposal}
    if not intent.scope and context.current is None:
        return {"status": "ACTUAL_SESSION_CONTEXT_REQUIRED"}
    selection = _selection(reader, intent, context, turn)
    if selection["status"] not in {"CURRENT_UNSAVED", "ACTIVE_CHECKPOINT", "PAUSED_CHECKPOINT", "CLOSED_CHECKPOINT"}:
        return {"status": selection["status"]}
    if selection["status"] == "CLOSED_CHECKPOINT":
        return {"status": "ALREADY_CLOSED_NO_PROPOSAL"}
    proposal["session_state"] = selection["status"]
    if "checkpoint" in selection:
        page = selection["checkpoint"].data
        row = page["records"][0]
        if (type(row["revision"]) is not int or type(page["revision"]) is not int
                or not 0 <= row["revision"] <= page["revision"]):
            raise ReadFailure("INVALID_SESSION_REVISION")
        proposal |= {"owner_revision": page["revision"], "session_revision": row["revision"]}
    else:
        proposal["verification_required"] = "AUTHORITATIVE_ABSENCE_AND_OPENING_EVIDENCE"
    proposal["pending"] = ["EXACT_OBSERVATION_PLAN", "TRUSTED_EVIDENCE", "AUTHORIZATION"]
    return {"status": "PROPOSAL_ONLY", "proposal": proposal}


SELECTORS = {
    "get_due_reviews": "as_of overdue_only",
    "get_progress_summary": "from to grain",
    "get_learning_roadmap": "section track_id topic_id",
    "get_attempt_history": "attempt_id skill scope from to session_id source_ref_id attempt_type",
    "get_item_state": "entry_keys",
    "get_my_profile": "",
    "get_event_receipt": "event_id",
}


def validate_scope(intent, route):
    name, scope = intent.name, intent.scope
    session = "session_id skill source_ref_id topic_id unit_key"
    vocabulary = "activity entry_keys source_ref_id"
    if route in {"session", "proposal"}:
        allowed = session
        if name in {"REVIEW_SESSION_VOCABULARY", "REVIEW_RECENT_SESSION"}:
            allowed += " " + vocabulary
        if name == "CONFIGURE_AUTO_SAVE":
            allowed = "enabled"
    elif name in VOCAB_DAYS:
        allowed = vocabulary
    elif name == "REVIEW_ERRORS":
        allowed = "mode skill session_id source_ref_id from to group_id"
    elif name == "REVIEW_FREQUENTLY_FORGOTTEN":
        allowed = "from to"
    elif name == "REVIEW_DUE_VOCABULARY":
        allowed = SELECTORS["get_due_reviews"]
    elif name == "CHECK_SYNC":
        allowed = SELECTORS["get_event_receipt"]
    elif name == "VIEW_PROGRESS":
        mode = scope.get("mode", "summary")
        operation = {"summary": "get_progress_summary", "curriculum": "get_learning_roadmap",
                     "practice": "get_attempt_history", "items": "get_item_state", "profile": "get_my_profile"}.get(mode)
        allowed = "mode " + SELECTORS.get(operation, "")
    elif route == "evidence":
        allowed = "skill part question_type principle_ids"
    elif name == "START_PRACTICE":
        allowed = "skill volume test passage section part item_id item_ids item_numbers topic_id source_id"
    elif name == "VIEW_ROADMAP":
        allowed = ""
    elif name == "LEARN_TEXTBOOK_UNIT":
        allowed = "unit_key source_id"
    else:
        allowed = "topic_id unit_key expression item_id"
    if set(scope) - set(allowed.split()):
        raise ReadFailure("EXACT_SCOPE_UNAVAILABLE")
    for key, value in scope.items():
        if key in {"test", "passage", "section"}:
            valid = type(value) is int and 1 <= value <= 99
        elif key in {"enabled", "overdue_only"}:
            valid = type(value) is bool
        elif key == "item_numbers":
            valid = (isinstance(value, (list, tuple)) and 0 < len(value) <= 20
                     and all(type(number) is int and 1 <= number <= 999 for number in value))
        elif key in {"item_ids", "entry_keys", "principle_ids"}:
            valid = (isinstance(value, (list, tuple)) and 0 < len(value) <= 20
                     and all(isinstance(item, str) and 0 < len(item) <= 1000 for item in value))
        else:
            valid = isinstance(value, str) and 0 < len(value) <= 256
        if not valid:
            raise ReadFailure("INVALID_SCOPE")


DAILY_LANGUAGE = {"LEARN_VOCABULARY", "LEARN_COLLOCATION"}


def _daily_teaching(corpus, intent, context, mode):
    """Select GitHub teaching content without accessing learner state."""
    active = context.active_task
    if active and active.scope and (active.name == intent.name
            or (intent.name == "LEARN_VOCABULARY" and active.name == "LEARN_TEXTBOOK_UNIT")):
        validate_scope(active, "corpus")
        intent = active
    return corpus.resolve(intent, mode=mode) | {
        "daily_review_status": "NOT_REQUESTED", "item_history_status": "UNKNOWN",
    }


def _route(reader, corpus, intent, context, turn, submission):
    name, scope = intent.name, intent.scope
    if not context.actual_turn:
        return {"status": "DISCUSSION"}
    if name in {"DISCUSSION", "UNKNOWN", "CONFIRM_ACTION"}:
        return {"status": name}
    route = INTENTS.get(name, {}).get("route")
    mode = _assessment_mode(context, turn)
    if name in SAVE_ACTIONS and route == "proposal":
        return _propose(reader, intent, context, turn)
    if name in FEEDBACK and route == "feedback":
        if mode is AssessmentMode.MISMATCH:
            return {"status": "SCOPE_MISMATCH", "stage": Stage.AWAITING_RESPONSE}
        if not isinstance(turn, LearnerTurn) or turn.exercise is None:
            return {"status": "EXACT_EXERCISE_REQUIRED", "stage": Stage.PREPARATION}
        if mode is AssessmentMode.ACTIVE:
            return corpus.feedback(turn, submission=submission)
    if mode is not AssessmentMode.CLEAR:
        status = {AssessmentMode.ACTIVE: "AWAITING_RESPONSE", AssessmentMode.MISMATCH: "SCOPE_MISMATCH",
                  AssessmentMode.UNVERIFIED: "ASSESSMENT_CONTEXT_REQUIRED"}[mode]
        return {"status": status, "stage": Stage.AWAITING_RESPONSE}
    if name == "DEFAULT":
        # Default selection is knowledge-only; never silently resume a personal read.
        for candidate in (context.active_task, context.default, Intent("LEARN_VOCABULARY")):
            if candidate is not None and INTENTS.get(candidate.name, {}).get("learner_state_access") == "NONE":
                if INTENTS[candidate.name]["route"] in {"corpus", "evidence", "feedback"}:
                    return _route(reader, corpus, candidate, context, turn, submission)
        return {"status": "UNSUPPORTED_ROUTE"}
    if route not in RETRIEVAL_ROUTES:
        return {"status": "UNSUPPORTED_ROUTE"}
    validate_scope(intent, route)
    if route == "session":
        saved_resume = name == "RESUME" and any(
            marker in normalize(turn.message)
            for marker in ("phiên học đã lưu", "tiến độ đã lưu"))
        if name == "RESUME" and not scope and not saved_resume and context.active_task is not None:
            # The caller already holds the current activity. Do not rediscover saved sessions.
            return {"status": "CURRENT_ACTIVITY_AVAILABLE"}
        if name == "VIEW_SESSION_SUMMARY" and not scope and context.current and context.current.unsaved:
            return {"status": "CURRENT_ACTIVITY_AVAILABLE"}
        selection_context = replace(context, current=None) if saved_resume else context
        result = _selection(reader, intent, selection_context, turn)
        if "checkpoint" in result and (name == "REVIEW_SESSION_VOCABULARY" or "activity" in scope):
            pages = _vocabulary(reader, scope, mode=mode, session_id=result["session_id"])
            same_snapshot([result["checkpoint"], *pages])
            result["pages"] = pages
        return result
    if route == "read":
        if name == "REVIEW_ERRORS" and not scope and context.current_errors_available:
            if not any(marker in normalize(turn.message) for marker in ("trước đây", "đã lưu", "lịch sử", "historical", "previous")):
                return {"status": "CURRENT_ERRORS_AVAILABLE"}
        if name == "REVIEW_TODAY_VOCABULARY" and not scope and context.current_vocabulary_available:
            return {"status": "CURRENT_VOCABULARY_AVAILABLE"}
        if name in VOCAB_DAYS:
            return {"status": "OK", "pages": _vocabulary(reader, scope, mode=mode, period=VOCAB_DAYS[name])}
        profile = None
        try:
            queries = _read_queries(intent, context)
        except ReadFailure as exc:
            if exc.code != "LEARNER_DATE_REQUIRED" or context.now is None or context.now.utcoffset() is None:
                raise
            profile = reader.first(Query.build("get_my_profile"))
            today = context.now.astimezone(ZoneInfo(profile.data["timezone"])).date().isoformat()
            queries = _read_queries(intent, replace(context, local_date=today))
        pages = [reader.first(query) for query in queries]
        if profile:
            same_snapshot([profile, *pages])
        status = {"REVIEW_DUE_VOCABULARY": "RECAP_ONLY_TRACE_MAY_REVEAL_TARGETS",
                  "CHECK_SYNC": "RECEIPT_LOOKUP_ONLY" if "event_id" in scope else "CONNECTION_ONLY"}.get(name, "OK")
        return {"status": status, "pages": pages}
    if name in DAILY_LANGUAGE and not scope:
        return _daily_teaching(corpus, intent, context, mode)
    return corpus.resolve(intent, mode=mode)


def route_turn(message, reader, corpus, *, proposal=None, context=None, exercise=None, submission=None):
    context = context or Context()
    turn = message if isinstance(message, LearnerTurn) else LearnerTurn(message, exercise)
    if exercise is not None and exercise is not turn.exercise:
        return {"version": REGISTRY["version"], "intent": "UNKNOWN", "status": "SCOPE_MISMATCH"}
    observed = isinstance(submission, ObservedSubmission) and submission.turn is turn
    mode = _assessment_mode(context, turn)
    if proposal is not None and mode is not AssessmentMode.CLEAR:
        proposal = Intent(proposal.name)
    intent = classify(turn.message, None if observed else proposal, actual_turn=context.actual_turn)
    if observed and intent.name not in SAVE_ACTIONS | FEEDBACK | {"DISCUSSION"}:
        intent = Intent("SUBMIT_ANSWERS")
    if intent.name == "UNKNOWN" and context.actual_turn and not turn.message.strip():
        intent = Intent("DEFAULT")
    try:
        result = _route(reader, corpus, intent, context, turn, submission)
    except ReadFailure as exc:
        reason = exc.code if mode is AssessmentMode.CLEAR else "FEEDBACK_UNAVAILABLE"
        result = {"status": "UNAVAILABLE", "reason": reason}
    return {"version": REGISTRY["version"], "intent": intent.name, **result}
