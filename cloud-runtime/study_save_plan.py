"""Private multi-event review preparation using P06.4's existing planner.

Only trusted, authenticated ingress may supply scope, action and attested snapshot.
This pure module has no MCP route, credential, grant issuance or write capability.
The digest is a preview binding, not a learner confirmation.
"""
import json
from evidence import check_shape
from planning import prepare, canonical, digest, HOSTED_LIFECYCLE

class StudyPlanDenied(ValueError):
    pass

def verify_manifest(manifest, scope, session, revision):
    if (manifest["owner_id"] != scope["owner_id"] or
            manifest["installation_id"] != scope["installation_id"] or
            manifest["resource"] != scope["resource"] or
            manifest["session_id"] != session or
            manifest["initial_owner_revision"] != revision or
            manifest["mode"] != "manual" or manifest["operation"] != "append_observations" or
            manifest["close_event_id"] is not None or manifest["pending"]):
        raise StudyPlanDenied("STUDY_MANIFEST_SCOPE_MISMATCH")
    events, batches = [], set()
    for batch in manifest["batches"]:
        doc = batch["document"]
        if (not doc["events"] or doc["batch_id"] in batches or
                digest(doc) != batch["digest"] or
                any(e["policy_version"] != batch["policy"] for e in doc["events"])):
            raise StudyPlanDenied("STUDY_BATCH_MISMATCH")
        batches.add(doc["batch_id"])
        events.extend(doc["events"])
    ids = [e["event_id"] for e in events]
    if (not ids or len(set(ids)) != len(ids) or ids != manifest["required_event_ids"] or
            ids != [e["event_id"] for e in manifest["evidence"]]):
        raise StudyPlanDenied("STUDY_EVENT_ID_MISMATCH")
    for i, event in enumerate(events):
        if (event["session_id"] != session or event["expected_revision"] != revision + i or
                event["event_type"] in {"SESSION_CLOSED", "SESSION_PAUSED", "SESSION_RESUMED"}):
            raise StudyPlanDenied("STUDY_EVENT_SCOPE_MISMATCH")
        check_shape("proposal", {"version": "p06-3-assessment-proposal-v1", "event": event})
    return ids

def prepare_review(scope, session, snapshot, action, opening=None, pending=()):
    if action.get("kind") != "manual":
        raise StudyPlanDenied("STUDY_MANUAL_INTENT_REQUIRED")
    # Reject duplicate observation IDs rather than silently deduplicating conflicting evidence.
    rows = snapshot["observations"]
    ids = [row["event"]["event_id"] for row in rows]
    if len(set(ids)) != len(ids):
        raise StudyPlanDenied("STUDY_DUPLICATE_OBSERVATION")
    report = prepare(scope, session, snapshot, "manual", action, opening, pending,
                     lifecycle_policy=HOSTED_LIFECYCLE)
    manifest = report.get("manifest")
    if manifest is None:
        return report | {"write_performed": False, "write_authorized": False}
    required = verify_manifest(manifest, scope, session, snapshot["owner_revision"])
    # Freeze by value. No mutable references to the caller's snapshot may escape.
    frozen = json.loads(canonical(manifest))
    return {"status": "PREVIEW_ONLY", "manifest": frozen, "manifest_digest": digest(frozen),
            "session_id": session, "revision": snapshot["owner_revision"],
            "expected_final_revision": snapshot["owner_revision"] + len(required),
            "required_event_ids": required, "proposed": json.loads(canonical(report["proposed"])),
            "already_committed": list(report["already_committed"]),
            "write_performed": False, "write_authorized": False}
