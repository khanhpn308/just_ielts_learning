"""One manual re-encounter of the existing authored synthetic item."""
from uuid import uuid4

from evidence import POLICY, event_id
from native_capture import capture_encounter
from native_first_save import snapshot
from operator_approval import prepare
from save_orchestration import _events, resume_save

REVISION = 2
PENDING = {"status": "PENDING", "code": "VERIFY_BEFORE_RETRY"}
ACTIVITY_BINDING = {"expected_activity_revision", "expected_activity_digest"}


def checked_request(scope, body, *, catalog, owner, installation, session):
    document, _, revision = prepare(scope, body)
    scope, body = document["scope"], document["body"]
    manifest = body["manifest"]
    events = _events(manifest, session)
    if (revision != REVISION or (scope["owner_id"], scope["installation_id"], body["session_id"])
            != (owner, installation, session) or not ACTIVITY_BINDING <= body.keys()
            or manifest["session_status"] != "active"
            or type(manifest["initial_session_revision"]) is not int
            or manifest["close_event_id"] is not None or len(manifest["batches"]) != 1
            or len(events) != 1 or len(manifest["evidence"]) != 1):
        raise ValueError("CONTINUATION_SCOPE_DENIED")
    event, proof = events[0], manifest["evidence"][0]
    if (event["event_type"] != "ITEM_REENCOUNTERED" or event["policy_version"] != POLICY
            or event["source"] != catalog.source or event["payload"] != {
                "entry_key": catalog.key, "evidence_type": "authored-reencounter"}
            or proof["kind"] != "attestation" or proof["event_id"] != event["event_id"]
            or event_id(proof["id"]) != event["event_id"]):
        raise ValueError("CONTINUATION_EVENT_DENIED")
    return document


def prepare_continuation(native, reader, learner_input, private_output, *, catalog, session,
                         introduction, export_request):
    """Capture one actual acknowledgement and export a frozen authorization request.

    The export describes what the independent operator is being asked to approve.
    """
    profile, checkpoint, item, receipt = snapshot(reader, session, catalog.key, [introduction])
    if (profile["revision"] != REVISION or len(checkpoint["records"]) != 1
            or checkpoint["records"][0]["status"] != "active"
            or len(item["records"]) != 1 or item["records"][0]["found"] is not True
            or item["records"][0]["item"]["first_session_id"] != session
            or len(receipt["records"]) != 1
            or receipt["records"][0]["committed_revision"] != REVISION
            or receipt["records"][0]["policy_version"] != POLICY):
        raise ValueError("CONTINUATION_BASELINE_CHANGED")
    if native.action(str(uuid4()), "open").get("status") != "OBSERVED":
        return PENDING
    captured = capture_encounter(native, learner_input, private_output, introduction=introduction)
    if captured.get("status") != "OBSERVED":
        return captured
    observation = captured["observation"]
    event = {**{k: observation[k] for k in ("session_id", "source", "observed_at", "local_date",
                                            "timezone", "utc_offset_seconds")},
             "event_type": "ITEM_REENCOUNTERED", "event_id": event_id(observation["observation_id"]),
             "policy_version": POLICY, "contract_version": 1, "expected_revision": REVISION,
             "payload": {"entry_key": catalog.key, "evidence_type": "authored-reencounter"}}
    attested = native.validate_current({"version": "p06-3-assessment-proposal-v1", "event": event})
    if (attested.get("status") != "VALIDATED" or attested.get("write_authorized") is not False
            or attested.get("attestation", {}).get("event_id") != event["event_id"]):
        return PENDING
    action = str(uuid4())
    native.action(action, "message", text="Lưu kết quả buổi học")
    preview = native.prepare_save(action)
    if (preview.get("manifest") or {}).get("required_event_ids") != [event["event_id"]]:
        return PENDING
    return export_request(str(uuid4()), preview["proposal_digest"])


def finish_continuation(native, reader, submission, document, *, current_scope, execute):
    """Reconcile first. Only the exact still-current independently approved request can write."""
    scope, body = document["scope"], document["body"]
    manifest = body["manifest"]
    reference = {"session_id": body["session_id"], "manifest_id": body["grant_id"],
                 "manifest_digest": body["confirmation"]["proposal_digest"]}
    plans = native.list_registered()
    if plans.get("status") != "OK":
        return PENDING
    same = any(plan["manifest_id"] == reference["manifest_id"]
               and plan["manifest_digest"] == reference["manifest_digest"]
               for plan in plans["manifests"])
    may_execute = execute and scope == current_scope
    if same:
        return resume_save(native, reader, reference, manifest, execute=may_execute)
    if not may_execute or len(plans["manifests"]) >= 21:
        return PENDING

    # A lost authorize response may leave registration committed. A new invocation
    # first looks up this exact identity and never replaces its event or grant ID.
    registered = submission.call("authorize", body)
    if (registered.get("status") != "REGISTERED"
            or registered.get("manifest_id") != reference["manifest_id"]
            or registered.get("manifest_digest") != reference["manifest_digest"]):
        return PENDING
    return resume_save(native, reader, reference, manifest, execute=True)
