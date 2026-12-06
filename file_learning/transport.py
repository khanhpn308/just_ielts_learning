"""Bounded transport recovery and latency helpers. No learner-state writes."""
import json
import math
import re
from datetime import datetime

from file_learning.records import digest, parse_object

RETRY = re.compile(r"[a-f0-9]{64}")
BOT_ID = 41898282
BRANCH_REQUEST = re.compile(r"refs/heads/ielts-request/([1-9][0-9]{0,9})/([a-f0-9]{64})/([1-9][0-9]{0,5})")
RECOVERABLE = frozenset({"initialize", "start", "save", "close_empty", "errors", "due", "report", "sync_preview",
                         "set_workload_default"})
SUCCESS = frozenset({"INITIALIZED", "ALREADY_INITIALIZED", "NOT_INITIALIZED",
                     "SAVED", "CLOSED_EMPTY", "LOCKED", "RESUME_ACTIVE",
                     "READ_ONLY", "UP_TO_DATE", "PREVIEW", "SYNCED", "PROFILE_UPDATED"})


def is_worker(comment):
    user = comment.get("user") or {}
    app = comment.get("performed_via_github_app") or {}
    return (user.get("id") == BOT_ID and user.get("login") == "github-actions[bot]"
            and user.get("type") == "Bot" and app.get("slug") == "github-actions")


def prior_terminal(comments, request):
    """Return terminal result only for the same request; legacy results block replay."""
    binding = digest(request)
    terminal = None
    for comment in reversed(comments):
        if not is_worker(comment):
            continue
        try:
            result = parse_object(comment["body"].encode(), max_bytes=1_000_000)
        except (ValueError, TypeError, KeyError):
            continue
        if "request_digest" in result and result["request_digest"] != binding:
            raise ValueError("REQUEST_BINDING_CONFLICT")
        if result.get("status") in SUCCESS | {"NOT_SAVED"} and terminal is None:
            terminal = (result if "request_digest" in result else
                        {"status": "LEGACY_TERMINAL", "code": "EXISTING_TERMINAL_RESULT"})
    return terminal


def retry_digest(body):
    token = parse_object(body.encode(), max_bytes=256)
    if (set(token) != {"operation", "approved_digest"} or token["operation"] != "retry"
            or not isinstance(token["approved_digest"], str)
            or not RETRY.fullmatch(token["approved_digest"])):
        raise ValueError("INVALID_RETRY_COMMAND")
    return token["approved_digest"]


def transport_status(result=None, *, matched_run=None):
    if result:
        status = result.get("status")
        if status in SUCCESS:
            return "VERIFIED"
        if status == "NOT_SAVED":
            return "FAILED"
        if status == "RUNNING" and matched_run != "completed":
            return "RUNNING"
        if status == "LEGACY_TERMINAL":
            return "UNKNOWN"
        if status == "PENDING":
            return "UNKNOWN"
    if matched_run in ("queued", "in_progress", "waiting", "requested", "pending"):
        return "RUNNING"
    return "UNKNOWN" if matched_run == "completed" else "PENDING_TRIGGER"


def elapsed_seconds(start, end):
    delta = (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds()
    if delta < 0:
        raise ValueError("INVALID_LATENCY_ORDER")
    return delta


def percentiles(samples):
    """Nearest rank, with count; no population claim from a small sample."""
    values = sorted(samples)
    if any(not math.isfinite(v) or v < 0 for v in values):
        raise ValueError("INVALID_LATENCY")
    return {"n": len(values),
            **{f"p{p}": values[math.ceil(len(values) * p / 100) - 1] if values else None
               for p in (50, 95)}}


def latency_report(rows):
    return {key: percentiles([elapsed_seconds(row[start], row[end]) for row in rows
                              if row.get(start) and row.get(end)])
            for key, start, end in (("trigger_seconds", "request_at", "run_created_at"),
                                    ("worker_result_seconds", "run_created_at", "result_at"),
                                    ("end_to_end_seconds", "request_at", "result_at"))}


if __name__ == "__main__":
    import sys
    print(json.dumps(latency_report(json.load(sys.stdin)), sort_keys=True))
