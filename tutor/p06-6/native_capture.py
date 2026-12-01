"""R04.4A private reference capture, synthetic local qualification only.

The host must supply private learner streams and a scoped NativeBridge.
Never register this function or its inputs as model tools. An acknowledgement
records a re-encounter, not independent recall or assessment. No save here.
"""
import json
from uuid import UUID, uuid4

PENDING = {"status": "PENDING", "code": "PRIVATE_CAPTURE_UNAVAILABLE"}


def _uuid(value):
    try:
        return isinstance(value, str) and str(UUID(value)) == value
    except (ValueError, TypeError, AttributeError):
        return False


def capture_encounter(native, reader, writer, *, introduction):
    """Display the actual pinned item and require a distinct private response.

    introduction is supplied by the trusted host, not by the model or learner
    input. The engine validates the link. Return the private observation only
    after a successful engine capture; the host must validate it separately.
    A failed display or decline can leave a durable presentation pending;
    do not retry blindly, claim a completed encounter, or silently defer it.
    """
    if not _uuid(introduction):
        return dict(PENDING)
    try:
        shown = native.action(str(uuid4()), "present")
        if not isinstance(shown, dict) or shown.get("status") != "TEACHING_PRESENTED":
            return dict(PENDING)
        exercise = shown.get("exercise_id")
        item = shown.get("item")
        if (not _uuid(exercise) or not isinstance(item, dict)
                or set(item) != {"expression", "meaning_vi"}
                or any(not isinstance(v, str) or not v.strip() for v in item.values())):
            return dict(PENDING)
        display = json.dumps(item, ensure_ascii=True, sort_keys=True, indent=2)
        if len(display.encode("utf-8")) > 8192:
            return dict(PENDING)
        message = display + "\nType SEEN to acknowledge this item, or DECLINE.\n"
        if writer.write(message) != len(message):
            return dict(PENDING)
        writer.flush()
        answer = reader.readline(16)
        if answer != "SEEN\n":
            return {"status": "REJECTED", "code": "ENCOUNTER_NOT_ACKNOWLEDGED"}
        action = str(uuid4())
        captured = native.action(action, "encounter", exercise_id=exercise,
                                 introduction=introduction)
        if not isinstance(captured, dict) or captured.get("status") != "OBSERVED":
            return dict(PENDING)
        obs = captured.get("observation")
        if (not isinstance(obs, dict) or obs.get("observation_id") != action
                or obs.get("exercise_id") != exercise or obs.get("action") != "encounter"
                or obs.get("mode") != "teaching"):
            return dict(PENDING)
        return {"status": "OBSERVED", "observation": obs}
    except Exception:
        # Do not emit private input, exception text, or partial data.
        return dict(PENDING)
