"""Reference private review renderer. Not a native channel or production UI."""
import json
from bridge import MAX_PRIVATE_BYTES


def render_review(preview):
    """Render the entire returned review as inert text; no confirmation side effect.

    The private caller displays this text and obtains a separate learner
    decision bound to the displayed digest. Never send it to model context,
    logs or a shared terminal. No partial display counts as confirmation.
    """
    if (not isinstance(preview, dict)
            or not isinstance(preview.get("proposal_digest"), str)
            or not any(isinstance(preview.get(key), dict) for key in ("manifest", "proposal"))):
        return None
    try:
        text = json.dumps(preview, ensure_ascii=True, allow_nan=False, sort_keys=True, indent=2)
        if len(text.encode("utf-8")) > MAX_PRIVATE_BYTES:
            return None
        return text
    except (TypeError, ValueError, UnicodeError):
        return None
