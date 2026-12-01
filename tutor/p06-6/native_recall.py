"""R04.4B private reference recall. Synthetic lab only, not a model tool.

Use a trusted, previously taught item from the existing pinned P06.3 catalog.
The caller supplies the actual private learner streams, trusted catalog,
introduction and owner revision. No hosted enablement or save authorization.
"""
import json
from uuid import uuid4

from evidence import EVIDENCE_NOTE, POLICY, ERROR_POLICY, ERROR_SCOPE, error_payload, event_id, Rejected
from native_capture import PENDING, _uuid


def capture_recall(native, reader, writer, *, catalog, introduction, revision, hinted=False,
                   synthetic_error_group=None, synthetic_error_category=None,
                   error_group=None, error_category=None):
    """Show an engine-qualified cue, obtain one response, validate exact evidence.

    The engine enforces same-interaction exposure and validates the answer
    independently from the proposal. The trusted host must also qualify the
    channel and prior exposure; this reference is not proof of human recall.
    On uncertain/declined/unvalidated capture, preserve pending work for
    explicit reconciliation. No silent leave, retry, save or grading fallback.
    """
    if not _uuid(introduction) or type(revision) is not int or revision < 0 or type(hinted) is not bool:
        return dict(PENDING)
    synthetic = synthetic_error_group is not None or synthetic_error_category is not None
    approved = error_group is not None or error_category is not None
    if synthetic and approved:
        return dict(PENDING)
    error_only = synthetic or approved
    group = synthetic_error_group if synthetic else error_group
    category = synthetic_error_category if synthetic else error_category
    if error_only and (not _uuid(group) or not isinstance(category, str) or not category or ":" in category):
        return dict(PENDING)
    kind = "hinted_recall" if hinted else "begin_recall"
    mode = "assisted" if hinted else "independent"
    try:
        shown = native.action(str(uuid4()), kind, introduction=introduction)
        if not isinstance(shown, dict) or shown.get("status") != "AWAITING_RESPONSE":
            return dict(PENDING)
        exercise, cue = shown.get("exercise_id"), shown.get("prompt")
        if (not _uuid(exercise) or not isinstance(cue, str) or not cue.strip()
                or len(cue.encode("utf-8")) > 8192
                or set(shown) != {"status", "stage", "prompt", "exercise_id"}
                or shown.get("stage") != "AWAITING_RESPONSE"):
            return dict(PENDING)
        # Render as inert text, not executable markup or terminal control codes.
        message = json.dumps({"mode": mode, "prompt": cue}, ensure_ascii=True, sort_keys=True)
        message += "\nEnter your answer, or DECLINE to stop.\n"
        if writer.write(message) != len(message):
            return dict(PENDING)
        writer.flush()
        line = reader.readline(1002)
        if not isinstance(line, str) or not line.endswith("\n"):
            return dict(PENDING)
        response = line[:-1]
        if response == "DECLINE":
            return {"status": "REJECTED", "code": "RECALL_NOT_SUBMITTED"}
        if (not response.strip() or "\r" in response or "\n" in response or "\0" in response
                or len(response.encode("utf-8")) > 1000):
            return dict(PENDING)
        action = str(uuid4())
        captured = native.action(action, "submit", exercise_id=exercise, text=response)
        if not isinstance(captured, dict) or captured.get("status") != "OBSERVED":
            return dict(PENDING)
        obs = captured.get("observation")
        if (not isinstance(obs, dict) or obs.get("observation_id") != action
                or obs.get("exercise_id") != exercise or obs.get("action") != "submit"
                or obs.get("mode") != mode or obs.get("source") != catalog.source):
            return dict(PENDING)
        # Only now may the existing private catalog consult its pinned answer.
        outcome, mismatch = catalog.objective_outcome(response, mode)
        if outcome not in ({"assisted", "failed"} if hinted else {"recalled", "failed"}):
            return dict(PENDING)
        event = {
            **{k: obs[k] for k in ("session_id", "source", "observed_at", "local_date",
                                    "timezone", "utc_offset_seconds")},
            "event_id": event_id(action), "event_type": "ITEM_ASSESSED",
            "policy_version": POLICY, "contract_version": 1, "expected_revision": revision,
            "payload": {"entry_key": catalog.key, "assessment_kind": "review",
                        "outcome": outcome, "assistance": "hint" if hinted else "none",
                        "new_context": False, "evidence": EVIDENCE_NOTE},
        }
        if error_only:
            # A separate explicitly selected error-recording exercise; do not replace a
            # normally configured recall or invent a second observation ID.
            if outcome != "failed" or mismatch is not True:
                return dict(PENDING)
            policy = ERROR_POLICY if synthetic else POLICY
            event.update(event_type="ERROR_OBSERVED", policy_version=policy,
                         payload=error_payload(action, group, category, policy=policy,
                                               catalog=catalog, response=response))
        result = native.validate_current({"version": "p06-3-assessment-proposal-v1", "event": event})
        if not isinstance(result, dict) or result.get("status") not in {"VALIDATED", "ALREADY_VALIDATED"}:
            return dict(PENDING)
        att = result.get("attestation")
        if (result.get("write_authorized") is not False or not isinstance(att, dict)
                or att.get("scope") != (ERROR_SCOPE if error_only else "OBJECTIVE_EXACT_FORM")
                or att.get("observation_id") != action or att.get("event_id") != event["event_id"]):
            return dict(PENDING)
        return {"status": "VALIDATED", "outcome": outcome, "exercise_id": exercise,
                "attestation": att, "write_authorized": False}
    except Rejected:
        return dict(PENDING)
    except Exception:
        return dict(PENDING)
