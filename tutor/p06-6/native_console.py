"""Private reference review flow for a trusted local operator channel.

This is not a Codex tool, an authentication mechanism, or a live installation.
The host supplies already private streams and a scoped NativeBridge. Never
connect model output, a shared transcript, or an untrusted pipe to this input.
"""
import re
from uuid import uuid4

from native_review import render_review

DIGEST = re.compile(r"[0-9a-f]{64}")
DECLINED = {"status": "REJECTED", "code": "NATIVE_APPROVAL_NOT_RECEIVED"}
UNAVAILABLE = {"status": "PENDING", "code": "PRIVATE_REVIEW_UNAVAILABLE"}


def review_save(native, action_id, reader, writer):
    """Display exact save review, then accept a separate explicit decision.

    Only register an approved exact proposal; execution is a separate native
    operation. Never return the private preview to a model or emit it in logs.
    Caller must ensure the streams belong to the actual authorized learner.
    """
    preview = native.prepare_save(action_id)
    if not isinstance(preview, dict):
        return dict(UNAVAILABLE)
    digest = preview.get("proposal_digest")
    rendered = render_review(preview)
    if (not isinstance(digest, str) or not DIGEST.fullmatch(digest)
            or not isinstance(preview.get("manifest"), dict) or rendered is None):
        return dict(UNAVAILABLE)
    # Allocate the confirmation ID here, not in model context.
    confirmation_id = str(uuid4())
    message = rendered + "\nType APPROVE followed by a space and the displayed digest, or DECLINE.\n"
    try:
        if writer.write(message) != len(message):
            return dict(UNAVAILABLE)
        writer.flush()
        answer = reader.readline(80)
    except (OSError, ValueError, UnicodeError):
        return dict(UNAVAILABLE)
    if answer != "APPROVE " + digest + "\n":
        return dict(DECLINED)
    return native.confirm_save(confirmation_id, digest, approved=True)
