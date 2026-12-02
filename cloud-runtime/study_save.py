"""Bounded, private lexical study review. No model-created evidence or grants.
The issuer must supply the exact draft and a learner-confirmed private ticket.
This candidate deliberately refuses exercise/assessment claims until qualified.
"""
import json
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo

from evidence import event_id
from native_bootstrap import PILOT_SESSION, PILOT_INSTALLATION, RESOURCE, CLIENT, read_transport
from native_transport import document
from operator_approval import prepare as check_approval
from planning import digest
from retrieval import Reader
from save_orchestration import resume_save
from study_save_plan import prepare_review, verify_manifest
from submission import Submission

def pending(code):
    return {"status": "PENDING", "code": code}

def require(condition, code):
    if not condition:
        raise ValueError(code)

def snapshot(transport, scope):
    result = transport.durable(scope, "snapshot", {"session_id": PILOT_SESSION})
    require(result.get("status") == "OK" and not result["incomplete"]
            and result.get("auto_save") is False
            and result["checkpoint"]["status"] == "active"
            and result.get("pending_activities") == [], "STUDY_SNAPSHOT_UNAVAILABLE")
    return result

def proof(transport, scope, records, capture):
    sql = """select ielts_r04_study.proofs(%s::uuid,%s::uuid,%s::uuid,
              %s::uuid,%s::bigint,%s::jsonb,%s::boolean)"""
    refs = transport._ingress._run(sql, (
        scope["installation_id"], scope["owner_id"], PILOT_SESSION,
        scope["auth_session_id"], scope["jwt_expiry"],
        json.dumps(records, ensure_ascii=False, allow_nan=False), capture))
    require(isinstance(refs, list) and len(refs) == len(records), "STUDY_PROOF_UNAVAILABLE")
    return refs

def stamp(now):
    local = now.astimezone(ZoneInfo("Asia/Ho_Chi_Minh"))
    return {"observed_at": now.isoformat().replace("+00:00", "Z"),
            "local_date": local.date().isoformat(), "timezone": "Asia/Ho_Chi_Minh",
            "utc_offset_seconds": int(local.utcoffset().total_seconds())}

def build_records(catalog, item_ids, snap, scope, review_id, now):
    review = UUID(review_id)
    require(str(review) == review_id and review.version == 4, "STUDY_REVIEW_ID_INVALID")
    require(isinstance(item_ids, list) and 0 < len(item_ids) <= 30
            and all(isinstance(i, str) for i in item_ids)
            and len(set(item_ids)) == len(item_ids), "STUDY_ITEM_IDS_INVALID")
    require(all(row["committed"] for row in snap["observations"]), "UNRESOLVED_EVIDENCE")
    records, items, keys = [], [], set()
    for index, item_id in enumerate(item_ids):
        item = catalog.resolve(item_id)
        intro = item["introduction"]
        require(intro is not None, "STUDY_SOURCE_PENDING")
        key = intro["entry_key"]
        require(key not in keys, "STUDY_DUPLICATE_ITEM")
        keys.add(key)
        introductions = [row["event"] for row in snap["observations"]
                         if row["event"]["event_type"] == "ITEM_INTRODUCED"
                         and row["event"]["payload"]["entry_key"] == key]
        require(len(introductions) <= 1, "STUDY_INTRODUCTION_AMBIGUOUS")
        previous = introductions[0] if introductions else None
        if previous:
            require(previous["source"] == item["source"] and previous["payload"] == intro,
                    "STUDY_IDENTITY_CONFLICT")
        obsid = str(uuid5(review, "study-observation:" + item_id))
        eid = event_id(obsid)
        clock = stamp(now - timedelta(microseconds=len(item_ids) - index))
        obs = {"version": "p06-3-observation-v1", "installation_id": scope["installation_id"],
               "owner_id": scope["owner_id"], "auth_session_id": scope["auth_session_id"],
               "session_id": PILOT_SESSION, "client": "p06-7-chat-review-v1",
               "observation_id": obsid, "exercise_id": str(uuid5(review, "study-presentation:" + item_id)),
               "activity_ref": item_id, "source": item["source"],
               "action": "encounter" if previous else "introduce", "mode": "teaching",
               "medium": "text", **clock}
        event = {"event_id": eid, "event_type": "ITEM_REENCOUNTERED" if previous else "ITEM_INTRODUCED",
                 "session_id": PILOT_SESSION, "expected_revision": snap["owner_revision"] + index,
                 "contract_version": 1, "policy_version": "learning-policy-v1", "source": item["source"],
                 "payload": {"entry_key": key, "evidence_type": "authored-reencounter"} if previous else intro,
                 **clock}
        records.append({"version": "p06-3-evidence-v1",
                        "scope": "LEXICAL_ENCOUNTER" if previous else "LEXICAL_INTRODUCTION",
                        "observation": obs, "event": event,
                        "introduction_event_id": previous["event_id"] if previous else eid,
                        "eligible": True})
        items.append({"item_id": item_id, "expression": item["expression"], "meaning_vi": item["meaning_vi"],
                      "kind": item["kind"], "event_type": event["event_type"]})
    return records, items

def preview(payload, auth, transport, catalog):
    scope = transport._scope()
    snap = snapshot(transport, scope)
    require(snap["owner_revision"] == auth.profile(), "STUDY_REVISION_CHANGED")
    now = datetime.now(timezone.utc)
    records, items = build_records(catalog, payload["item_ids"], snap, scope, payload["review_id"], now)
    # Check the actual projection too: absence from the bounded capture page is
    # not sufficient evidence that an introduction is new.
    for record in records:
        event = record["event"]
        state = read_transport(auth, "get_item_state", {"filters": {"entry_keys": [event["payload"]["entry_key"]]}})
        rows = state["records"]
        require(state["revision"] == snap["owner_revision"] and len(rows) == 1
                and rows[0]["found"] is (event["event_type"] == "ITEM_REENCOUNTERED"),
                "STUDY_ITEM_STATE_MISMATCH")
    return freeze_preview(payload["review_id"], scope, snap, records, items, now, transport)

def freeze_preview(review_id, scope, snap, records, items, now, transport):
    refs = proof(transport, scope, records, False)
    rows = []
    for record, ref in zip(records, refs, strict=True):
        e = record["event"]
        dep = record["introduction_event_id"] if e["event_type"] in {"ITEM_REENCOUNTERED", "ITEM_ASSESSED", "ERROR_OBSERVED"} else None
        rows.append({"event": e, "reference": ref, "capture_order": e["observed_at"],
                     "committed": False, "introduction": dep, "introduction_committed": bool(dep),
                     "last_item_observed_at": None})
    action = {"kind": "manual", "id": str(uuid5(UUID(review_id), "study-save-action")), **stamp(now)}
    plan = prepare_review(scope, PILOT_SESSION, snap | {"observations": snap["observations"] + rows}, action)
    require(plan.get("status") == "PREVIEW_ONLY" and len(plan["manifest"]["batches"]) == 1
            and plan["required_event_ids"] == [r["event"]["event_id"] for r in records], "STUDY_PLAN_PENDING")
    confirmation_id = str(uuid5(UUID(review_id), "study-confirm-v1"))
    reference = {"session_id": PILOT_SESSION,
                 "manifest_id": str(uuid5(UUID(confirmation_id), "p06-4-grant-v1:" + plan["manifest_digest"])),
                 "manifest_digest": plan["manifest_digest"]}
    draft = {"scope": scope, "records": records, "manifest": plan["manifest"], "action": action,
             "confirmation_id": confirmation_id, "reference": reference}
    return {"status": "REVIEW_REQUIRED", "draft": draft, "items": items,
            "revision": plan["revision"], "expected_final_revision": plan["expected_final_revision"]}

class ExactRegistered:
    def __init__(self, submission, reference):
        self.submission, self.reference = submission, reference
    def select_registered(self, manifest_id, manifest_digest):
        require((manifest_id, manifest_digest) == (self.reference["manifest_id"], self.reference["manifest_digest"]),
                "STUDY_REFERENCE_MISMATCH")
        return self.submission.read(self.reference)
    def resume_registered(self):
        return self.submission.resume(self.reference)

def finish(draft, auth, transport, execute=False):
    scope, manifest, ref = draft["scope"], draft["manifest"], draft["reference"]
    current = transport._scope()
    require(all(scope[k] == current[k] for k in ("owner_id", "installation_id", "resource", "client")),
            "STUDY_OWNER_CHANGED")
    ids = verify_manifest(manifest, scope, PILOT_SESSION, manifest["initial_owner_revision"])
    require(ref["session_id"] == PILOT_SESSION and digest(manifest) == ref["manifest_digest"]
            and len(ids) <= 30 and len(manifest["batches"]) == 1, "STUDY_DRAFT_MISMATCH")
    same_session = all(scope[k] == current[k] for k in ("owner_id", "installation_id", "resource", "client", "auth_session_id"))
    allowed = {"read", "list"} | ({"authorize", "execute"} if execute and same_session else set())
    def request(s, op, body):
        require(s == current and op in allowed, "STUDY_OPERATION_DENIED")
        return transport.durable(s, op, body)
    sub = Submission(PILOT_INSTALLATION, RESOURCE, CLIENT, auth._token, request, session_verifier=transport.verify)
    reader = Reader(lambda op, args: read_transport(auth, op, args))
    native = ExactRegistered(sub, ref)
    plans = sub.call("list", {"session_id": PILOT_SESSION})
    require(plans.get("status") == "OK", "STUDY_LIST_UNAVAILABLE")
    registered = any(p["manifest_id"] == ref["manifest_id"] and p["manifest_digest"] == ref["manifest_digest"]
                     for p in plans["manifests"])
    if registered:
        return verified_engine(resume_save(native, reader, ref, manifest, execute=execute and same_session))
    if not execute or not same_session:
        return pending("NO_VERIFIED_REGISTRATION") | {"reference": ref}
    require(len(plans["manifests"]) < 21, "STUDY_MANIFEST_LIMIT")
    before = snapshot(transport, current)
    require(before["owner_revision"] == manifest["initial_owner_revision"] == auth.profile(),
            "STUDY_REVISION_CHANGED")
    require(all(row["committed"] or row["event"]["event_id"] in ids for row in before["observations"]),
            "UNRESOLVED_EVIDENCE")
    require(datetime.now(timezone.utc) - datetime.fromisoformat(draft["action"]["observed_at"])
            < timedelta(minutes=30), "STUDY_REVIEW_EXPIRED")
    # A manual manifest binds the action ID, not the preview-time clock.
    # Issue the explicit manual action at the actual confirmed execution time;
    # retain every reviewed event, timestamp, ID and manifest digest unchanged.
    action = draft["action"] | stamp(datetime.now(timezone.utc))
    records = draft["records"]
    require([r["event"] for r in records] == manifest["batches"][0]["document"]["events"],
            "STUDY_RECORD_MISMATCH")
    proof(transport, current, records, True)
    after = snapshot(transport, current)
    plan = prepare_review(current, PILOT_SESSION, after, action)
    require(plan.get("manifest") == manifest, "STUDY_ATTESTED_MANIFEST_CHANGED")
    body = {"session_id": PILOT_SESSION, "grant_id": ref["manifest_id"],
            "action": action, "confirmation": {"id": draft["confirmation_id"], "decision": "approved",
            "proposal_digest": ref["manifest_digest"]}, "opening": None, "manifest": manifest,
            "expected_activity_revision": after["activity_revision"], "expected_activity_digest": after["activity_digest"]}
    check_approval(current, body)
    sql = """WITH inserted AS (
       INSERT INTO ielts_r04_approval.approvals
       (approval_id,grant_id,scope,request_body,approved_revision,expires_at)
       VALUES (%s::uuid,%s::uuid,%s::jsonb,%s::jsonb,%s,statement_timestamp()+interval '4 minutes')
       ON CONFLICT DO NOTHING) SELECT true"""
    require(transport._save._run(sql, (draft["confirmation_id"],ref["manifest_id"],
            document(current), document(body), manifest["initial_owner_revision"])) is True,
            "STUDY_APPROVAL_UNAVAILABLE")
    result = sub.call("authorize", body)
    require(result.get("status") == "REGISTERED" and result.get("manifest_id") == ref["manifest_id"]
            and result.get("manifest_digest") == ref["manifest_digest"], "STUDY_REGISTRATION_UNVERIFIED")
    return verified_engine(resume_save(native, reader, ref, manifest, execute=True))

def study_save(operation, payload, auth, transport, catalog):
    if operation == "study_preview":
        return preview(payload, auth, transport, catalog)
    if operation in {"study_status", "study_confirm"}:
        return finish(payload, auth, transport, execute=operation == "study_confirm")
    raise ValueError("STUDY_OPERATION_DENIED")

def verified_engine(result):
    # Derive completion only after exact manifest and P05 verification.
    # Preserve the historical P065 status for diagnosis.
    if result.get("status") != "SAVE_VERIFIED":
        return result
    return result | {"engine_raw_status": result.get("engine_status"),
                     "engine_status": "OBSERVATIONS_VERIFIED"}

def recover_registered(request, reader, session, revision):
    """Read latest registered confirmation; never authorize, execute or retry."""
    from retrieval import Query
    fields = ("event_id", "batch_id", "committed_revision", "commit_sequence",
              "payload_hash", "policy_version")
    base = {"session_id": session, "revision": revision, "write_performed": False,
            "save_state": "UNKNOWN", "receipts": {}}
    def uncertain(code):
        return base | {"save_state": "UNCERTAIN", "code": code}
    try:
        listing = request("list", {"session_id": session})
        if (listing.get("status") != "OK" or listing.get("owner_revision") != revision
                or listing.get("session_id") != session or listing.get("incomplete") is not False):
            return uncertain("REGISTERED_LIST_UNVERIFIED")
        plans = listing["manifests"]
        if not isinstance(plans, list) or len(plans) > 20:
            return uncertain("REGISTERED_LIST_UNVERIFIED")
        if not plans:
            return base | {"save_state": "NO_REGISTERED_SAVE",
                           "code": "UNREGISTERED_CONFIRMATIONS_NOT_DISCOVERABLE"}
        plan = plans[0]
        ref = {"session_id": session, "manifest_id": plan["manifest_id"],
               "manifest_digest": plan["manifest_digest"]}
        require(str(UUID(ref["manifest_id"])) == ref["manifest_id"]
                and isinstance(ref["manifest_digest"], str)
                and len(ref["manifest_digest"]) == 64
                and all(c in "0123456789abcdef" for c in ref["manifest_digest"]),
                "STUDY_REFERENCE_MISMATCH")
        state = request("read", ref)
        if (state.get("session_id") != session or state.get("owner_revision") != revision
                or state.get("mode") != plan["mode"]):
            return uncertain("REGISTERED_READ_UNVERIFIED")
        latest = {"reference": ref, "registered_at": plan["registered_at"],
                  "mode": plan["mode"], "engine_raw_status": state.get("status"),
                  "engine_code": state.get("code")}
        result = base | {"latest_save": latest}
        if state.get("fully_saved") is not True:
            raw, code = state.get("status"), state.get("code")
            kind = ("EXPIRED" if raw == "NOT_SAVED" and code == "GRANT_EXPIRED"
                    else "FAILED" if raw in {"NOT_SAVED", "CONFLICT", "REJECTED", "DENIED"}
                    else "PENDING" if raw in {"PENDING", "PARTIALLY_SAVED"}
                    and code not in {"READBACK_UNAVAILABLE", "VERIFY_BEFORE_RETRY"}
                    else "UNCERTAIN")
            return result | {"save_state": kind}
        if (plan["mode"] != "manual" or state.get("code") != "OBSERVATIONS_VERIFIED"
                or state.get("pending_event_ids") != []
                or type(state.get("total_chunks")) is not int
                or state["total_chunks"] < 1
                or state.get("committed_chunks") != state["total_chunks"]):
            return result | {"save_state": "UNCERTAIN", "code": "MANIFEST_COMPLETION_UNVERIFIED"}
        chunks = state["receipts"]
        require(isinstance(chunks, list) and len(chunks) == state["total_chunks"]
                and all(isinstance(c, list) and c for c in chunks), "STUDY_RECEIPT_MISMATCH")
        expected = [r for chunk in chunks for r in chunk]
        ids = [r["event_id"] for r in expected]
        require(0 < len(ids) <= 30 and len(set(ids)) == len(ids), "STUDY_RECEIPT_MISMATCH")
        verified = {}
        for eid, engine in zip(ids, expected, strict=True):
            page = reader.first(Query.build("get_event_receipt", {"event_id": eid})).data
            rows = page["records"]
            require(page["revision"] == revision and len(rows) == 1
                    and rows[0]["status"] == "COMMITTED"
                    and rows[0]["event_id"] == eid
                    and rows[0]["committed_revision"] <= revision
                    and all(rows[0][k] == engine[k] for k in fields),
                    "STUDY_RECEIPT_MISMATCH")
            verified[eid] = rows[0]
        seq = [verified[eid]["committed_revision"] for eid in ids]
        require(seq == list(range(seq[0], seq[0] + len(seq))), "STUDY_RECEIPT_MISMATCH")
        return result | {"save_state": "SAVE_VERIFIED", "receipts": verified,
                         "latest_save": latest | {"engine_status": "OBSERVATIONS_VERIFIED",
                         "receipt_count": len(verified), "committed_revision": seq[-1]}}
    except Exception:
        return uncertain("VERIFY_BEFORE_RETRY")

def recover_study(auth, transport):
    scope = transport._scope()
    revision = auth.profile()
    def request(operation, body):
        require(operation in {"list", "read"}, "STUDY_OPERATION_DENIED")
        return transport.durable(scope, operation, body)
    reader = Reader(lambda op, args: read_transport(auth, op, args))
    result = recover_registered(request, reader, PILOT_SESSION, revision)
    if auth.profile() != revision:
        return {"session_id": PILOT_SESSION, "revision": None, "write_performed": False,
                "save_state": "UNCERTAIN", "code": "SNAPSHOT_CHANGED", "receipts": {}}
    return result

# Phase C1: a single pinned, previously introduced cloze slot. Do not infer
# correctness for unqualified responses or omit a verified error occurrence.
def exercise_context(auth, transport, catalog, now):
    scope = transport._scope()
    snap = snapshot(transport, scope)
    require(snap["owner_revision"] == auth.profile(), "STUDY_REVISION_CHANGED")
    require(all(row["committed"] for row in snap["observations"]), "UNRESOLVED_EVIDENCE")
    introductions = [row["event"] for row in snap["observations"]
                     if row["event"]["event_type"] == "ITEM_INTRODUCED"
                     and row["event"]["payload"]["entry_key"] == catalog.key]
    require(len(introductions) == 1 and introductions[0]["source"] == catalog.source,
            "STUDY_INTRODUCTION_REQUIRED")
    intro = introductions[0]
    today = stamp(now)["local_date"]
    # This pilot has a single long-lived session. Restrict this assessment to
    # a previous local day and do not allow same-day replay as a new assessment.
    require(intro["local_date"] < today, "STUDY_PRIOR_DAY_REQUIRED")
    require(not any(row["event"]["event_type"] == "ITEM_ASSESSED"
                    and row["event"]["payload"]["entry_key"] == catalog.key
                    and row["event"]["local_date"] == today for row in snap["observations"]),
            "STUDY_ALREADY_ASSESSED_TODAY")
    state = read_transport(auth, "get_item_state", {"filters": {"entry_keys": [catalog.key]}})
    require(state["revision"] == snap["owner_revision"] and len(state["records"]) == 1
            and state["records"][0]["found"] is True, "STUDY_ITEM_STATE_MISMATCH")
    return scope, snap, intro

def exercise_open(auth, transport, catalog):
    _, snap, _ = exercise_context(auth, transport, catalog, datetime.now(timezone.utc))
    return {"status": "EXERCISE_READY", "revision": snap["owner_revision"],
            "prompt": catalog.prompt, "exercise_ref": "EX-AUTH-VOC-EDU-01:3",
            "write_performed": False}

def build_assessment(catalog, response, mode, review_id, exercise_id, scope, snap, intro, now):
    from evidence import EVIDENCE_NOTE, ACTIVITY, Rejected, check_shape
    require(mode in {"independent", "assisted"} and isinstance(response, str)
            and 0 < len(response.strip()) <= 120, "STUDY_RESPONSE_REQUIRED")
    for identity in (review_id, exercise_id):
        u = UUID(identity)
        require(str(u) == identity and u.version == 4, "STUDY_REVIEW_ID_INVALID")
    try:
        outcome, mismatch = catalog.objective_outcome(response, mode)
    except Rejected:
        return {"status": "PENDING", "code": "STUDY_RESPONSE_NOT_QUALIFIED",
                "write_performed": False}
    obsid = str(uuid5(UUID(exercise_id), "study-exercise-observation-v1"))
    observed = stamp(now - timedelta(microseconds=1) if mismatch else now)
    obs = {"version": "p06-3-observation-v1", "installation_id": scope["installation_id"],
           "owner_id": scope["owner_id"], "auth_session_id": scope["auth_session_id"],
           "session_id": PILOT_SESSION, "client": "p06-7-chat-review-v1",
           "observation_id": obsid, "exercise_id": exercise_id, "activity_ref": ACTIVITY,
           "source": catalog.source, "action": "submit", "mode": mode,
           "medium": "text", **observed}
    event = {"event_id": event_id(obsid), "event_type": "ITEM_ASSESSED",
             "session_id": PILOT_SESSION, "expected_revision": snap["owner_revision"],
             "contract_version": 1, "policy_version": "learning-policy-v1", "source": catalog.source,
             "payload": {"entry_key": catalog.key, "outcome": outcome, "new_context": False,
                         "assessment_kind": "review", "assistance": "hint" if mode == "assisted" else "none",
                         "evidence": EVIDENCE_NOTE}, **observed}
    check_shape("proposal", {"version": "p06-3-assessment-proposal-v1", "event": event})
    record = {"version": "p06-3-evidence-v1", "scope": "OBJECTIVE_EXACT_FORM",
              "observation": obs, "event": event, "introduction_event_id": intro["event_id"],
              "eligible": True}
    item = {"item_id": catalog.source["item_id"], "expression": catalog.expression,
            "meaning_vi": catalog.introduction["meaning_vi"], "kind": "assessment",
            "event_type": "ITEM_ASSESSED", "outcome": outcome,
            "assistance": event["payload"]["assistance"],
            "submitted_answer": catalog.expression if outcome != "failed" else "không nhớ"}
    records, items = [record], [item]
    if mismatch:
        from evidence import error_payload, exact_record
        error_obsid = str(uuid5(UUID(exercise_id), "study-error-observation-v1"))
        error_exercise = str(uuid5(UUID(exercise_id), "study-error-proof-v1"))
        group = str(uuid5(UUID(error_obsid), "explicit-error-group-v1"))
        err_obs = obs | {"observation_id": error_obsid, "exercise_id": error_exercise, **stamp(now)}
        err_event = event | {"event_id": event_id(error_obsid), "event_type": "ERROR_OBSERVED",
                             "expected_revision": snap["owner_revision"] + 1,
                             "payload": error_payload(error_obsid, group, "word_form", policy="learning-policy-v1",
                                                      catalog=catalog, response=response), **stamp(now)}
        # Reuse the local-fixture semantic validator in memory only. The
        # returned hosted proof retains the real client and must pass SQL
        # hosted authority checks; never persist a local-fixture identity.
        checked = exact_record(catalog, {"observation": err_obs | {"client": "p06-3-local-fixture"},
                                         "response": response},
                               {"version": "p06-3-assessment-proposal-v1", "event": err_event}, intro["event_id"])
        err_record = checked | {"observation": err_obs}
        item["submitted_answer"] = err_event["payload"]["original_answer"]
        records.append(err_record)
        items.append({"item_id": catalog.source["item_id"], "expression": catalog.expression,
                      "kind": "error", "event_type": "ERROR_OBSERVED",
                      "category": "word_form", "original_answer": err_event["payload"]["original_answer"],
                      "verified_correction": err_event["payload"]["verified_correction"]})
    return {"status": "QUALIFIED", "record": record, "item": item, "records": records, "items": items}

def exercise_preview(payload, auth, transport, catalog):
    now = datetime.now(timezone.utc)
    scope, snap, intro = exercise_context(auth, transport, catalog, now)
    require(payload["revision"] == snap["owner_revision"], "STUDY_REVISION_CHANGED")
    result = build_assessment(catalog, payload["response"], payload["mode"], payload["review_id"],
                              payload["exercise_id"], scope, snap, intro, now)
    if result["status"] != "QUALIFIED":
        return result
    # Fail closed until the exact hosted SQL authority accepts this event.
    # Preview never calls capture=True or creates a grant.
    try:
        return freeze_preview(payload["review_id"], scope, snap, result["records"],
                              result["items"], now, transport)
    except Exception:
        return {"status": "PENDING", "code": "STUDY_ASSESSMENT_SAVE_NOT_QUALIFIED",
                "feedback": result["item"], "write_performed": False}
