"""Independent operator review primitive for the isolated synthetic pilot.

Call only in the operator-owned process with independently authenticated
storage. The callback is not a runtime/MCP capability. This module does not
authenticate an operator, provision credentials, or connect to a database.
"""
import hashlib
import json
import re
from uuid import UUID, uuid5

MAX_BYTES = 2 * 1024 * 1024
RESOURCE = "urn:ielts:r04:hosted-pilot"
CLIENT = "r04-native-qualification-v1"


def canonical(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False,
                      sort_keys=True, separators=(",", ":")).encode("utf-8")


def uuid_text(value):
    if not isinstance(value, str) or str(UUID(value)) != value:
        raise ValueError("INVALID_APPROVAL_ID")
    return value


def prepare(scope, body):
    """Validate and freeze the complete request, not just its manifest digest."""
    if type(scope) is not dict or type(body) is not dict:
        raise ValueError("INVALID_APPROVAL_DOCUMENT")
    if set(scope) != {"owner_id", "installation_id", "resource", "client",
                      "auth_session_id", "jwt_expiry"}:
        raise ValueError("INVALID_APPROVAL_SCOPE")
    if scope["resource"] != RESOURCE or scope["client"] != CLIENT:
        raise ValueError("INVALID_APPROVAL_SCOPE")
    for key in ("owner_id", "installation_id", "auth_session_id"):
        uuid_text(scope[key])
    if type(scope["jwt_expiry"]) is not int or scope["jwt_expiry"] <= 0:
        raise ValueError("INVALID_APPROVAL_SCOPE")
    required = {"session_id", "grant_id", "action", "confirmation", "opening", "manifest"}
    extra = {"expected_activity_revision", "expected_activity_digest"}
    if set(body) not in (required, required | extra):
        raise ValueError("INVALID_APPROVAL_DOCUMENT")
    session = uuid_text(body["session_id"])
    grant = uuid_text(body["grant_id"])
    action = body["action"]
    confirmation = body["confirmation"]
    manifest = body["manifest"]
    if not all(type(v) is dict for v in (action, confirmation, manifest)):
        raise ValueError("INVALID_APPROVAL_DOCUMENT")
    if set(confirmation) != {"id", "decision", "proposal_digest"}:
        raise ValueError("INVALID_APPROVAL_CONFIRMATION")
    approval = uuid_text(confirmation["id"])
    action_id = uuid_text(action["id"])
    digest = hashlib.sha256(canonical(manifest)).hexdigest()
    if (confirmation["decision"] != "approved" or confirmation["proposal_digest"] != digest
            or grant != str(uuid5(UUID(approval), "p06-4-grant-v1:" + digest))):
        raise ValueError("INVALID_APPROVAL_CONFIRMATION")
    revision = manifest["initial_owner_revision"]
    if (type(revision) is not int or revision < 0
            or (manifest["owner_id"], manifest["installation_id"], manifest["resource"],
                manifest["session_id"], manifest["action_id"], manifest["mode"],
                manifest["consent_basis"], manifest["operation"]) != (
                scope["owner_id"], scope["installation_id"], RESOURCE, session,
                action_id, "manual", "explicit", "append_observations")
            or action.get("kind") != "manual" or manifest.get("pending") != []):
        raise ValueError("INVALID_APPROVAL_BINDING")
    if extra <= set(body) and (type(body["expected_activity_revision"]) is not int
            or body["expected_activity_revision"] < 0
            or not isinstance(body["expected_activity_digest"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", body["expected_activity_digest"])):
        raise ValueError("INVALID_ACTIVITY_BINDING")
    frozen = canonical({"scope": scope, "body": body})
    if len(frozen) > MAX_BYTES:
        raise ValueError("APPROVAL_TOO_LARGE")
    return json.loads(frozen), hashlib.sha256(frozen).hexdigest(), revision


def review(scope, body, reader, writer, store):
    """Display exact frozen envelope; persist only after independent decision.

    store must be an independently authenticated operator-only capability.
    The operator's answer is never synthesized by this module.
    """
    document, request_digest, revision = prepare(scope, body)
    rendered = json.dumps(document, ensure_ascii=True, allow_nan=False, sort_keys=True, indent=2)
    message = rendered + "\nRequest digest: " + request_digest + "\nType APPROVE " + request_digest + " or DECLINE.\n"
    if writer.write(message) != len(message):
        return False
    writer.flush()
    if reader.readline(80) != "APPROVE " + request_digest + "\n":
        return False
    store(document["scope"], document["body"], revision)
    return True
