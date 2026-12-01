"""Private reference review flow for a trusted local operator channel.

This is not a Codex tool, an authentication mechanism, or a live installation.
The host supplies already private streams and a scoped NativeBridge. Never
connect model output, a shared transcript, or an untrusted pipe to this input.
"""
import hashlib
import json
import re
from uuid import uuid4

from native_review import render_review

DIGEST = re.compile(r"[0-9a-f]{64}")
DECLINED = {"status": "REJECTED", "code": "NATIVE_APPROVAL_NOT_RECEIVED"}
UNAVAILABLE = {"status": "PENDING", "code": "PRIVATE_REVIEW_UNAVAILABLE"}


def review_save(native, action_id, reader, writer, *, check_manifest=None):
    """Display the complete bound manifest; register only on separate approval.

    Never execute a registered save here. The private host must serialize
    review interactions and ensure streams belong to the authorized learner.
    A refusal or failed display invalidates the local matching preview.
    """
    digest = None
    try:
        preview = native.prepare_save(action_id)
        if not isinstance(preview, dict):
            return dict(UNAVAILABLE)
        digest = preview.get("proposal_digest")
        manifest = preview.get("manifest")
        rendered = render_review(preview)
        if (not isinstance(digest, str) or not DIGEST.fullmatch(digest)
                or not isinstance(manifest, dict) or rendered is None):
            return dict(UNAVAILABLE)
        # Same canonical representation as P06.4 planning.digest.
        canonical = json.dumps(manifest, ensure_ascii=False, allow_nan=False,
                               separators=(",", ":"), sort_keys=True).encode()
        if hashlib.sha256(canonical).hexdigest() != digest:
            return dict(UNAVAILABLE)
        if check_manifest is not None and check_manifest(manifest) is not True:
            return dict(UNAVAILABLE)
        confirmation_id = str(uuid4())
        if not approve_rendered(rendered, digest, reader, writer):
            return dict(DECLINED)
        return native.confirm_save(confirmation_id, digest, approved=True)
    except Exception:
        # A confirmation transport error is not proof of no registration.
        return dict(UNAVAILABLE)
    finally:
        if isinstance(digest, str):
            native.discard_save_review(digest)


def approve_rendered(rendered, digest, reader, writer):
    """Require the learner to type the digest of the complete preview."""
    message = rendered + "\nType APPROVE followed by a space and the displayed digest, or DECLINE.\n"
    if writer.write(message) != len(message):
        raise OSError("PRIVATE_REVIEW_UNAVAILABLE")
    writer.flush()
    return reader.readline(80) == "APPROVE " + digest + "\n"
