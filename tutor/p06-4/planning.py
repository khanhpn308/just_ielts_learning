"""Build immutable P06.4 preparation manifests from trusted captures and a database snapshot."""
import json
from datetime import datetime
from hashlib import sha256
from uuid import UUID, uuid5

from contract import wire
from evidence import check_shape

LEXICAL = {"ITEM_INTRODUCED", "ITEM_REENCOUNTERED", "ITEM_ASSESSED"}
TRANSITIONS = {"session_end": "SESSION_CLOSED", "pause_save": "SESSION_PAUSED"}
CLOCK = ("observed_at", "local_date", "timezone", "utc_offset_seconds")
CHECKPOINT = ("current_item", "next_action", "attempted_scope", "observed_outcomes")
SYNTHETIC = "p03-synthetic-v1"
HOSTED_LIFECYCLE = "session-lifecycle-v1"
LIFECYCLE_POLICIES = frozenset({SYNTHETIC, HOSTED_LIFECYCLE})
POLICY = "learning-policy-v1"
VERSION = "p06-4-manifest-v1"
MAX_EVENTS = 100
MAX_BODY = 256 * 1024
MAX_PAYLOAD = 32 * 1024
MAX_REVISION = 2**53 - 1


def canonical(document):
    return json.dumps(document, ensure_ascii=False, allow_nan=False, separators=(",", ":"), sort_keys=True).encode()


def digest(document):
    return sha256(canonical(document)).hexdigest()


def depth(value):
    if isinstance(value, dict):
        value = value.values()
    elif not isinstance(value, list):
        return 1
    return 1 + max((depth(child) for child in value), default=0)


def event_bound(event):
    # JSONB text adds separators. Count them conservatively before the SQL bound check.
    payload = json.dumps(event["payload"], ensure_ascii=False, allow_nan=False).encode()
    return len(payload) <= MAX_PAYLOAD and depth(event) <= 14


def batches(session_id, events):
    """Split contiguous policy runs and enforce the exact compact UTF-8 request size."""
    result, current = [], []
    placeholder = "00000000-0000-0000-0000-000000000000"

    def finish(chunk):
        batch_id = str(uuid5(UUID(session_id), VERSION + ":" + digest(chunk)))
        document = {"batch_id": batch_id, "events": chunk}
        result.append({"document": document, "digest": digest(document), "policy": chunk[0]["policy_version"]})

    for event in events:
        if not event_bound(event) or len(wire({"batch_id": placeholder, "events": [event]})) > MAX_BODY:
            raise ValueError("EVENT_BOUNDS_EXCEEDED")
        if current and (event["policy_version"] != current[0]["policy_version"]
                        or len(current) == MAX_EVENTS
                        or len(wire({"batch_id": placeholder, "events": [*current, event]})) > MAX_BODY):
            finish(current)
            current = []
        current.append(event)
    if current:
        finish(current)
    return result


def lifecycle(session, capture, event_type, payload, revision, *, lifecycle_policy=SYNTHETIC):
    if lifecycle_policy not in LIFECYCLE_POLICIES or event_type not in {"SESSION_OPENED", *TRANSITIONS.values()}:
        raise ValueError("LIFECYCLE_POLICY_DENIED")
    event = {
        "event_id": str(uuid5(UUID(session), VERSION + ":" + event_type + ":" + capture["id"])),
        "event_type": event_type, "session_id": session, "expected_revision": revision,
        "contract_version": 1, "policy_version": lifecycle_policy, "payload": payload,
        **{key: capture[key] for key in CLOCK},
    }
    check_shape("proposal", {"version": "p06-3-assessment-proposal-v1", "event": event})
    return event


def prepare(scope, session, snapshot, mode, action, opening=None, pending=(), *, lifecycle_policy=SYNTHETIC):
    if lifecycle_policy not in LIFECYCLE_POLICIES:
        raise ValueError("LIFECYCLE_POLICY_DENIED")
    """The caller supplies only authenticated action context and server-owned observation records."""
    checkpoint = snapshot["checkpoint"]
    revision = snapshot["owner_revision"]
    report = {
        "status": "PENDING", "session_id": session, "mode": mode, "owner_revision": revision,
        "checkpoint": checkpoint, "unfinished": {key: checkpoint.get(key) for key in CHECKPOINT} if checkpoint else {},
        "already_committed": [], "pending": list(pending), "proposed": [], "manifest": None,
    }
    if checkpoint and checkpoint["status"] == "closed":
        return report | {"status": "ALREADY_CLOSED"}
    if checkpoint and checkpoint["status"] not in {"active", "paused"}:
        return report | {"reason": "SESSION_STATUS_UNAVAILABLE"}

    events, evidence = [], []
    latest = snapshot["last_observed_at"]
    if snapshot["incomplete"]:
        return report | {"reason": "EVIDENCE_PAGE_INCOMPLETE"}

    def add(event, reference):
        events.append(event)
        evidence.append({"event_id": event["event_id"], **reference})
        summary = {"event_id": event["event_id"], "event_type": event["event_type"], "observed_at": event["observed_at"]}
        summary.update({key: event["payload"][key] for key in ("entry_key", "outcome", "error_id", "group_id", "skill", "category") if key in event["payload"]})
        report["proposed"].append(summary)

    if not checkpoint:
        if not opening or not (snapshot["observations"] or report["pending"]):
            return report | {"reason": "NO_OBSERVED_SESSION_WORK"}
        opened = lifecycle(session, opening, "SESSION_OPENED", opening["checkpoint"], revision, lifecycle_policy=lifecycle_policy)
        add(opened, {"kind": "opening", "id": opening["id"]})
        latest = opened["observed_at"]
        report["unfinished"] = {key: opening["checkpoint"].get(key) for key in CHECKPOINT}

    # The frozen times determine chronology. Trusted capture order breaks ties.
    available = set()
    for row in sorted(snapshot["observations"], key=lambda row: (
        datetime.fromisoformat(row["event"]["observed_at"]), row["capture_order"],
    )):
        event, reference = row["event"], row["reference"]
        event_id = event["event_id"]
        if row["committed"]:
            available.add(event_id)
            report["already_committed"].append(event_id)
            continue
        dependency = row["introduction"]
        lexical = event["event_type"] in LEXICAL and event["policy_version"] == POLICY
        synthetic_error = (event["event_type"] == "ERROR_OBSERVED" and event["policy_version"] == SYNTHETIC
                           and lifecycle_policy == SYNTHETIC and mode in {"manual", "pause_save", "session_end"})
        approved_error = (event["event_type"] == "ERROR_OBSERVED" and event["policy_version"] == POLICY
                          and mode in {"manual", "pause_save", "session_end"})
        if (not (lexical or synthetic_error or approved_error)
                or event["session_id"] != session or not event_bound(event)):
            reason = "MANDATORY_EVENT_UNSUPPORTED"
        elif checkpoint and checkpoint["status"] != "active":
            reason = "PAUSED_OBSERVATION_REQUIRES_RECONCILIATION"
        elif any(value and datetime.fromisoformat(event["observed_at"]) < datetime.fromisoformat(value)
                 for value in (latest, row["last_item_observed_at"])):
            reason = "STALE_OBSERVATION_TIME"
        elif event["expected_revision"] != revision + len(events):
            reason = "ATTESTED_REVISION_MISMATCH"
        elif dependency and dependency not in available and not row["introduction_committed"]:
            reason = "INTRODUCTION_NOT_COMMITTED"
        else:
            reason = None
        if reason:
            report["pending"].append({"id": reference["id"], "reason": reason, "required": True})
            continue
        add(event, {"kind": "attestation", **reference, "depends_on": dependency})
        available.add(event_id)
        latest = event["observed_at"]

    if any(row["required"] for row in report["pending"]):
        return report | {"reason": "REQUIRED_EVIDENCE_PENDING"}
    if not checkpoint and len(events) == 1:
        return report | {"reason": "NO_OBSERVED_SESSION_WORK"}
    if mode in TRANSITIONS:
        if mode == "pause_save" and checkpoint and checkpoint["status"] != "active":
            return report | {"reason": "INVALID_SESSION_TRANSITION"}
        if latest and datetime.fromisoformat(action["observed_at"]) < datetime.fromisoformat(latest):
            return report | {"reason": "STALE_ACTION_TIME"}
        if mode == "session_end" and report["unfinished"].get("current_item") and not report["unfinished"].get("next_action"):
            return report | {"reason": "UNFINISHED_CHECKPOINT_INCOMPLETE"}
        event = lifecycle(session, action, TRANSITIONS[mode], report["unfinished"], revision + len(events), lifecycle_policy=lifecycle_policy)
        add(event, {"kind": "action", "id": action["id"]})
    if not events:
        return report | {"status": "NO_NEW_OBSERVATIONS"}
    if revision + len(events) > MAX_REVISION:
        return report | {"reason": "REVISION_LIMIT"}

    chunks = batches(session, events)
    manifest = {
        "version": VERSION, "action_id": action["id"], "mode": mode,
        "operation": {"session_end": "append_and_close", "pause_save": "append_and_pause"}.get(mode, "append_observations"),
        "consent_basis": "standing" if mode == "auto" else "explicit",
        "installation_id": scope["installation_id"], "resource": scope["resource"], "owner_id": scope["owner_id"],
        "initial_owner_revision": revision, "session_id": session,
        "initial_session_revision": checkpoint["revision"] if checkpoint else None,
        "session_status": checkpoint["status"] if checkpoint else None,
        "policy": POLICY, "consent_version": snapshot["consent_version"],
        "required_event_ids": [event["event_id"] for event in events],
        "evidence": evidence, "batches": chunks,
        "close_event_id": events[-1]["event_id"] if mode == "session_end" else None,
        "pending": report["pending"], "unfinished": report["unfinished"],
    }
    return report | {"manifest": manifest, "reason": (
        "DURABLE_MANIFEST_REQUIRED" if len(chunks) > 1 else "PERSISTENCE_UNAVAILABLE"
    )}
