"""Private Tutor save orchestration over existing P064/P065 and P05 interfaces.

No new authority: the host supplies an already authorized NativeBridge, private
learner streams and authenticated Reader. Never expose this module as a model
callback or construct evidence from a chat claim.
"""
from copy import deepcopy
from uuid import UUID

from native_console import review_save
from planning import digest, VERSION
from retrieval import Query, same_snapshot

EXPLICIT_MODES = {"manual", "pause_save", "session_end"}
MAX_EVENTS = 130
RECEIPT_FIELDS = ("event_id", "batch_id", "committed_revision", "commit_sequence", "payload_hash")


def _pending(code, reference=None):
    return {"status": "PENDING", "code": code, "reference": reference}


def _uuid(value):
    return isinstance(value, str) and str(UUID(value)) == value


def _events(manifest, session):
    """Inspect, never modify, the engine-generated manifest."""
    if (manifest["version"] != VERSION or manifest["session_id"] != session
            or manifest["mode"] not in EXPLICIT_MODES
            or manifest["consent_basis"] != "explicit"):
        raise ValueError("EXPLICIT_MANIFEST_REQUIRED")
    events = [event for batch in manifest["batches"]
              for event in batch["document"]["events"]]
    ids = [event["event_id"] for event in events]
    revision = manifest["initial_owner_revision"]
    if (type(revision) is not int or revision < 0
            or not 0 < len(events) <= MAX_EVENTS
            or ids != manifest["required_event_ids"] or len(set(ids)) != len(ids)
            or not all(_uuid(eid) for eid in ids)
            or any(event["session_id"] != session
                   or event["expected_revision"] != revision + i
                   for i, event in enumerate(events))):
        raise ValueError("MANIFEST_MISMATCH")
    return events


def register_save(native, session, action_id, learner_input, private_output):
    """Review explicit save and register only; never execute.

    The returned manifest and reference are private recovery context, not a
    credential or a model-supplied grant. An unknown registration requires
    existing exact selection/reconciliation, not a fresh automatic save.
    """
    captured = None

    def check(manifest):
        nonlocal captured
        try:
            _events(manifest, session)
            captured = deepcopy(manifest)
            return True
        except (KeyError, TypeError, ValueError, AttributeError):
            return False

    result = review_save(native, action_id, learner_input, private_output,
                         check_manifest=check)
    if result.get("status") != "REGISTERED":
        if result.get("status") == "REJECTED" and result.get("code") == "NATIVE_APPROVAL_NOT_RECEIVED":
            return result
        return {"status": result.get("status", "PENDING"),
                "code": result.get("code", "REGISTRATION_NOT_VERIFIED"),
                "reviewed_manifest": captured}
    try:
        reference = {"session_id": session, "manifest_id": result["manifest_id"],
                     "manifest_digest": result["manifest_digest"]}
        if not _uuid(reference["manifest_id"]) or digest(captured) != reference["manifest_digest"]:
            raise ValueError("REFERENCE_MISMATCH")
    except (KeyError, TypeError, ValueError):
        return _pending("REGISTRATION_REFERENCE_UNVERIFIED") | {"reviewed_manifest": captured}
    return {"status": "REGISTERED", "reference": reference, "reviewed_manifest": captured}


def resume_save(native, reader, reference, reviewed_manifest, *, execute=False):
    """Read exact registration; execute only on explicit trusted host request.

    P065 owns idempotency, stale revision handling and timeout recovery. A
    verified result additionally requires matching authenticated P05 receipts.
    Default is read-only. Never retry using a new manifest or new event IDs.
    """
    safe_ref = None
    try:
        session = reference["session_id"]
        if (not _uuid(session) or not _uuid(reference["manifest_id"])
                or digest(reviewed_manifest) != reference["manifest_digest"]):
            return _pending("EXACT_REFERENCE_REQUIRED")
        events = _events(reviewed_manifest, session)
        safe_ref = {key: reference[key] for key in
                    ("session_id", "manifest_id", "manifest_digest")}
        state = native.select_registered(safe_ref["manifest_id"], safe_ref["manifest_digest"])
        if execute is True and state.get("code") == "NEXT_CHUNK_REQUIRED":
            if state.get("session_id") != session or state.get("mode") != reviewed_manifest["mode"]:
                return _pending("EXACT_REFERENCE_REQUIRED", safe_ref)
            state = native.resume_registered()
        if state.get("fully_saved") is not True:
            return {"status": state.get("status", "PENDING"),
                    "code": state.get("code", "SAVE_NOT_VERIFIED"), "reference": safe_ref}
        if state.get("session_id") != session or state.get("mode") != reviewed_manifest["mode"]:
            return _pending("EXACT_REFERENCE_REQUIRED", safe_ref)
        mode = reviewed_manifest["mode"]
        if (mode == "session_end" and state.get("status") != "CLOSED_VERIFIED"
                or mode == "pause_save" and (state.get("code") != "BATCHES_VERIFIED"
                    or (state.get("checkpoint") or {}).get("status") != "paused")
                or mode == "manual" and state.get("code") != "OBSERVATIONS_VERIFIED"):
            return _pending(state.get("code", "LIFECYCLE_READBACK_REQUIRED"), safe_ref)
        engine_receipts = [receipt for chunk in state["receipts"] for receipt in chunk]
        if len(engine_receipts) != len(events):
            return _pending("RECEIPT_MISMATCH", safe_ref)
        pages = [reader.first(Query.build("get_event_receipt", {"event_id": e["event_id"]}))
                 for e in events]
        same_snapshot(pages)
        receipts = []
        for event, page, engine_receipt in zip(events, pages, engine_receipts, strict=True):
            rows = page.data["records"]
            if (len(rows) != 1 or rows[0]["event_id"] != event["event_id"]
                    or rows[0]["committed_revision"] != event["expected_revision"] + 1
                    or rows[0]["policy_version"] != event["policy_version"]
                    or any(rows[0][field] != engine_receipt[field] for field in RECEIPT_FIELDS)):
                return _pending("RECEIPT_MISMATCH", safe_ref)
            receipts.append(rows[0])
        return {"status": "SAVE_VERIFIED", "reference": safe_ref,
                "receipts": receipts, "engine_status": state["status"],
                "revision": pages[0].data["revision"]}
    except Exception:
        # No raw exception strings or credentials; unknown does not mean rollback.
        return _pending("VERIFY_BEFORE_RETRY", safe_ref)


def save_from_private_review(native, reader, session, action_id, learner_input, private_output):
    """Execute an explicitly reviewed save through the existing authorized host.

    Only a trusted host supplies the actual private learner streams and scoped
    bridge/reader. This is not a model-callable MCP action or a write activation.
    Preserve the exact reference on incomplete/uncertain outcomes for recovery.
    """
    registered = register_save(native, session, action_id, learner_input, private_output)
    if registered.get("status") != "REGISTERED":
        return registered
    reference = registered["reference"]
    manifest = registered["reviewed_manifest"]
    result = resume_save(native, reader, reference, manifest, execute=True)
    if result.get("status") != "SAVE_VERIFIED":
        # Retain immutable reviewed data privately; retry only exact reference.
        return {**result, "reference": reference, "reviewed_manifest": manifest}
    return {**result, "presentation": hosted_ui_result(result, reference, manifest)}


def hosted_ui_result(result, reference, reviewed_manifest):
    """Presentation only, called with authoritative private host results.

    A synthetic local fixture cannot be labeled a hosted save. This function
    neither authorizes nor executes anything. Never expose it as a tool that
    accepts a model-supplied receipt or manifest.
    """
    pending = {"status": "PENDING", "persisted": False, "code": "SAVE_NOT_VERIFIED"}
    try:
        if (reviewed_manifest["resource"] != "urn:ielts:r04:hosted-pilot"
                or result.get("status") != "SAVE_VERIFIED"
                or result.get("reference") != reference
                or digest(reviewed_manifest) != reference["manifest_digest"]):
            return pending
        events = _events(reviewed_manifest, reference["session_id"])
        receipts = result["receipts"]
        revision = result["revision"]
        if (not isinstance(receipts, list) or len(receipts) != len(events)
                or type(revision) is not int
                or revision < events[-1]["expected_revision"] + 1
                or any(receipt["event_id"] != event["event_id"]
                       or receipt["committed_revision"] != event["expected_revision"] + 1
                       or receipt["policy_version"] != event["policy_version"]
                       or receipt["status"] != "committed"
                       for receipt, event in zip(receipts, events, strict=True))):
            return pending
        return {"status": "VERIFIED_SAVE", "synthetic": False, "persisted": True,
                "digest": reference["manifest_digest"], "revision": revision,
                "receipt": {"verified": True, "manifest_digest": reference["manifest_digest"],
                            "events": [event["event_id"] for event in events]}}
    except (KeyError, TypeError, ValueError, AttributeError):
        return pending
