"""Read-only cross-conversation restoration over the existing P05 Reader.

The host supplies an already authorized Reader, its supported operations and
trusted time. No transport, authorization, database writes or chat history here.
"""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from retrieval import Query, ReadFailure, date_window
from routing import classify

OPERATIONS = frozenset({
    "get_my_profile", "get_progress_summary", "get_my_sessions",
    "get_session_summary", "get_due_reviews", "get_recent_vocabulary",
    "get_item_state", "get_open_errors", "get_event_receipt",
})
ALIASES = {
    "hôm nay học gì": "DEFAULT", "hôm nay tôi học gì": "DEFAULT",
    "ôn tập từ vựng": "REVIEW_DUE_VOCABULARY", "sửa lỗi sai": "REVIEW_ERRORS",
}
INTENTS = frozenset({"RESUME", "VIEW_PROGRESS", "DEFAULT",
                     "REVIEW_DUE_VOCABULARY", "REVIEW_ERRORS"})


def recovery_intent(message):
    if not isinstance(message, str):
        return None
    phrase = " ".join(message.strip().casefold().rstrip("?! .").split())
    if phrase in ALIASES:
        return ALIASES[phrase]
    name = classify(message).name
    return name if name in INTENTS else None


class SnapshotChanged(Exception):
    pass


class Recovery:
    """One instance per conversation is sufficient; every restore reads afresh.

    candidate_keys must be canonical keys resolved by the pinned corpus adapter.
    receipt_ids must be exact references from trusted save results. Absence of a
    receipt never proves an uncommitted save. Outputs are private learner data.
    """
    def __init__(self, reader, operations):
        self.reader = reader
        self.operations = frozenset(operations) & OPERATIONS

    def restore(self, message, *, now, candidate_keys=(), receipt_ids=(), session_id=None):
        intent = recovery_intent(message)
        if intent is None:
            return {"status": "UNSUPPORTED_INTENT", "write_performed": False}
        if (not isinstance(now, datetime) or now.utcoffset() is None
                or len(candidate_keys) > 100 or len(receipt_ids) > 20
                or not all(isinstance(k, str) and k for k in candidate_keys)
                or not all(isinstance(k, str) and k for k in receipt_ids)):
            return {"status": "INVALID_SCOPE", "write_performed": False}
        # Discard an inconsistent snapshot in its entirety, never combine revisions.
        for _ in range(2):
            try:
                return self._restore(intent, now, tuple(dict.fromkeys(candidate_keys)),
                                     tuple(dict.fromkeys(receipt_ids)), session_id)
            except SnapshotChanged:
                continue
        return {"status": "UNAVAILABLE", "reason": "SNAPSHOT_CHANGED",
                "next_action": "RETRY_READ", "write_performed": False}

    def _restore(self, intent, now, keys, receipts, selected):
        missing = {}
        state = {"intent": intent, "status": "OK", "write_performed": False,
                 "profile": None, "revision": None, "local_date": None,
                 "progress": None, "session_history": None, "unfinished": None,
                 "checkpoint": None, "due_reviews": None, "recent_vocabulary": None,
                 "item_states": {}, "errors": None, "receipts": {},
                 "save_state": "UNKNOWN", "learner_state": "UNKNOWN",
                 "session_state": "UNKNOWN", "limitations": missing}
        snapshot = None

        def read(label, op, filters=None, limit=None):
            nonlocal snapshot
            if op not in self.operations:
                missing[label] = "CAPABILITY_UNAVAILABLE"
                return None
            try:
                page = self.reader.first(Query.build(op, filters, limit)).data
            except ReadFailure:
                missing[label] = "RETRIEVAL_UNAVAILABLE"
                return None
            stamp = (page["revision"], page["timezone"])
            if snapshot is not None and stamp != snapshot:
                raise SnapshotChanged()
            snapshot = stamp
            return page

        def bounded(page):
            if page is None:
                return None
            return {"records": page["records"], "total_matching": page["total_matching"],
                    "complete": not page["has_more"], "meta": page["meta"]}

        profile = read("profile", "get_my_profile")
        if profile is None:
            state.update(status="UNAVAILABLE", next_action="RETRY_READ")
            return state
        state["profile"] = profile["records"][0]
        state["revision"] = profile["revision"]
        today = now.astimezone(ZoneInfo(profile["timezone"])).date().isoformat()
        state["local_date"] = today
        window = date_window({}, today, 30)
        state["progress"] = bounded(read("progress", "get_progress_summary",
                                         window | {"grain": "day"}, 50))
        history = read("session_history", "get_my_sessions", {"status": "all"}, 10)
        state["session_history"] = bounded(history)
        candidates = read("unfinished", "get_my_sessions", {"status": "candidates"}, 10)
        state["unfinished"] = bounded(candidates)
        if candidates is not None:
            rows = candidates["records"]
            if selected is not None:
                target = selected
            elif len(rows) == 1 and not candidates["has_more"]:
                target = rows[0]["session_id"]
            else:
                target = None
            if target is not None:
                detail = read("checkpoint", "get_session_summary", {"session_id": target})
                if detail is not None and len(detail["records"]) == 1:
                    row = detail["records"][0]
                    state["checkpoint"] = row
                    state["session_state"] = {
                        "active": "ACTIVE", "paused": "PAUSED",
                        "closed": "CLOSED_UNFINISHED" if row["current_item"] or row["next_action"]
                                  else "COMPLETED",
                    }.get(row["status"], "UNKNOWN")
                else:
                    missing["checkpoint"] = "CHECKPOINT_UNAVAILABLE"
            elif rows or candidates["has_more"]:
                state["session_state"] = "SELECT_SESSION"
            elif history is not None and not history["has_more"] and not history["records"]:
                state["session_state"] = "NONE"
            elif history is not None and history["records"] and all(
                    r["status"] == "closed" and not r["current_item"] and not r["next_action"]
                    for r in history["records"]):
                state["session_state"] = "COMPLETED"

        due = read("due_reviews", "get_due_reviews", {"as_of": today}, 10)
        if due is not None:
            # P05 selects the oldest due items. Do not reduce SRS or infer a lapse.
            if any(not r["next_review_date"] or r["next_review_date"] > today
                   for r in due["records"]):
                missing["due_reviews"] = "INVALID_DUE_EVIDENCE"
            else:
                state["due_reviews"] = bounded(due)
                state["due_reviews"]["records"] = sorted(
                    due["records"], key=lambda r: (r["next_review_date"], r["entry_key"]))
        state["recent_vocabulary"] = bounded(read(
            "recent_vocabulary", "get_recent_vocabulary", window | {"activity": "introductions"}, 20))
        state["errors"] = bounded(read("errors", "get_open_errors", {}, 10))

        for start in range(0, len(keys), 20):
            chunk = keys[start:start+20]
            page = read("item_states", "get_item_state", {"entry_keys": list(chunk)})
            found = {r["entry_key"]: r for r in page["records"]} if page is not None else {}
            for key in chunk:
                row = found.get(key)
                if row is None:
                    state["item_states"][key] = {"classification": "UNKNOWN", "record": None}
                else:
                    state["item_states"][key] = {
                        "classification": "PREVIOUSLY_STUDIED" if row["found"] else "NOT_FOUND",
                        "record": row}
        for event in receipts:
            page = read("receipts", "get_event_receipt", {"event_id": event})
            state["receipts"][event] = page["records"][0] if page and page["records"] else None
        if receipts:
            # This verifies only referenced events, not full manifest completion.
            state["save_state"] = ("REFERENCED_RECEIPTS_PRESENT"
                                   if all(state["receipts"].values()) else "UNRESOLVED")

        if state["revision"] > 0 or (history and history["records"]) or (
                state["recent_vocabulary"] and state["recent_vocabulary"]["records"]) or (
                state["due_reviews"] and state["due_reviews"]["records"]) or (
                any(v["classification"] == "PREVIOUSLY_STUDIED" for v in state["item_states"].values())):
            state["learner_state"] = "RETURNING"
        elif (state["revision"] == 0 and state["session_state"] == "NONE"
              and all(state[field] is not None and state[field]["complete"]
                      and not state[field]["records"]
                      for field in ("recent_vocabulary", "due_reviews", "errors"))
              and state["progress"] is not None
              and state["progress"]["meta"]["current_state"]["scheduled_items"] == 0):
            state["learner_state"] = "FRESH"
        # A recent window is not a complete learned-vocabulary inventory.
        state["vocabulary_coverage"] = "EXACT_KEYS_AND_RECENT_WINDOW_ONLY"
        state["status"] = "PARTIAL" if missing else "OK"
        state["next_action"] = recommend(state)
        return state


def recommend(state):
    """Explicit intent first; otherwise resume, due reviews, curriculum."""
    intent = state["intent"]
    session = state["session_state"]
    due, errors = state["due_reviews"], state["errors"]
    if intent == "VIEW_PROGRESS":
        return "SHOW_PROGRESS" if state["progress"] is not None else "RETRY_PROGRESS"
    if intent == "REVIEW_ERRORS":
        return "REVIEW_ERRORS" if errors and errors["records"] else (
            "NO_OPEN_ERRORS" if errors is not None and errors["complete"] else "RETRY_ERRORS")
    if intent != "REVIEW_DUE_VOCABULARY":
        if session == "SELECT_SESSION":
            return "SELECT_SESSION"
        if session == "ACTIVE":
            return "CONTINUE_ACTIVE_CHECKPOINT"
        if session == "PAUSED":
            return "RESUME_PAUSED_CHECKPOINT_WITH_AUTHORIZED_LIFECYCLE"
        if session == "CLOSED_UNFINISHED":
            return "CONTINUATION_LINK_REQUIRED"
        if session == "UNKNOWN":
            return "RETRY_SESSION_DISCOVERY"
    if due is None:
        return "RETRY_DUE_REVIEWS"
    if due["records"]:
        return "REVIEW_DUE_VOCABULARY"
    if not due["complete"]:
        return "RETRY_DUE_REVIEWS"
    if intent == "REVIEW_DUE_VOCABULARY":
        return "NO_DUE_REVIEWS"
    return "RESOLVE_PINNED_CURRICULUM_AND_CHECK_ITEM_KEYS"
