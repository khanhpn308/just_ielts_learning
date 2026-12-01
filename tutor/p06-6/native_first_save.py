"""R04.7C.2 first-save reference for a separately authenticated private channel.

No credential collection, enrollment, public endpoint, or hosted write activation.
The caller must supply an already qualified scoped NativeBridge and P05 Reader.
The MCP synthetic UI is not an approval source. Never pass model-generated streams.
"""
import json
from uuid import UUID, uuid4, uuid5

from evidence import POLICY, event_id
from native_console import review_save
from planning import VERSION, SYNTHETIC, LIFECYCLE_POLICIES
from retrieval import Query, same_snapshot


def snapshot(reader, session, entry_key, events=()):
    queries = [Query.build("get_my_profile"),
               Query.build("get_session_summary", {"session_id": session}),
               Query.build("get_item_state", {"entry_keys": [entry_key]})]
    queries.extend(Query.build("get_event_receipt", {"event_id": event}) for event in events)
    pages = [reader.first(q) for q in queries]
    same_snapshot(pages)
    return [p.data for p in pages]


def exact_first_manifest(manifest, *, owner, installation, resource, session, opening_id,
                         introduction_id, introduction, lifecycle_policy=SYNTHETIC):
    """Restrict the reference run to exactly one opening and one introduction."""
    try:
        if (manifest["owner_id"], manifest["installation_id"], manifest["resource"],
                manifest["session_id"], manifest["initial_owner_revision"],
                manifest["initial_session_revision"], manifest["mode"],
                manifest["operation"], manifest["consent_basis"], manifest["close_event_id"]) != (
                owner, installation, resource, session, 0, None, "manual", "append_observations", "explicit", None):
            return False
        if manifest["pending"] or manifest["required_event_ids"] != [opening_id, introduction_id]:
            return False
        events = [event for batch in manifest["batches"] for event in batch["document"]["events"]]
        if len(events) != 2:
            return False
        first, second = events
        return (
            lifecycle_policy in LIFECYCLE_POLICIES
            and (first["event_id"], first["event_type"], first["session_id"], first["expected_revision"],
                 first["policy_version"]) == (opening_id, "SESSION_OPENED", session, 0, lifecycle_policy)
            and (second["event_id"], second["event_type"], second["session_id"], second["expected_revision"],
                 second["policy_version"], second["payload"]) ==
            (introduction_id, "ITEM_INTRODUCED", session, 1, POLICY, introduction)
        )
    except (KeyError, TypeError, ValueError):
        return False


def first_save(native, reader, learner_input, private_output, *, catalog, owner,
               installation, resource, session, lifecycle_policy=SYNTHETIC, bind_receipts=None):
    """One fresh synthetic learner, one item, explicit approval, verified readback.

    A failure may leave durable activity or an authorized manifest. Do not
    restart blindly; reconcile with the exact reference and authoritative reads.
    """
    reference = None
    event_ids = None
    pending = lambda: {"status": "PENDING", "reference": reference, "event_ids": event_ids}
    try:
        before = snapshot(reader, session, catalog.key)
        if (before[0]["revision"] != 0 or before[1]["records"] != []
                or len(before[2]["records"]) != 1 or before[2]["records"][0]["found"] is not False):
            return {"status": "REJECTED", "code": "NOT_FRESH_LEARNER"}
        open_action = str(uuid4())
        opened = native.action(open_action, "open")
        if opened.get("status") != "OBSERVED":
            return pending()
        shown = native.action(str(uuid4()), "present")
        exercise = shown.get("exercise_id")
        if (shown.get("status") != "TEACHING_PRESENTED" or not isinstance(exercise, str)
                or str(UUID(exercise)) != exercise
                or shown.get("item") != {"expression": catalog.expression,
                                         "meaning_vi": catalog.introduction["meaning_vi"]}):
            return pending()
        text = json.dumps(shown["item"], ensure_ascii=True, sort_keys=True)
        text += "\nType SEEN to acknowledge this synthetic introduction, or DECLINE.\n"
        if private_output.write(text) != len(text):
            return pending()
        private_output.flush()
        if learner_input.readline(16) != "SEEN\n":
            return {"status": "REJECTED", "code": "INTRODUCTION_NOT_ACKNOWLEDGED"}
        action = str(uuid4())
        captured = native.action(action, "introduce", exercise_id=exercise)
        obs = captured.get("observation")
        if (captured.get("status") != "OBSERVED" or not isinstance(obs, dict)
                or obs.get("observation_id") != action or obs.get("session_id") != session
                or obs.get("owner_id") != owner or obs.get("installation_id") != installation
                or obs.get("source") != catalog.source):
            return pending()
        introduction_id = event_id(action)
        opening_id = str(uuid5(UUID(session), VERSION + ":SESSION_OPENED:" + open_action))
        event_ids = [opening_id, introduction_id]
        event = {**{k: obs[k] for k in ("session_id", "source", "observed_at", "local_date",
                                         "timezone", "utc_offset_seconds")},
                 "event_id": introduction_id, "event_type": "ITEM_INTRODUCED",
                 "policy_version": POLICY, "contract_version": 1,
                 "expected_revision": 1, "payload": catalog.introduction}
        attested = native.validate_current({"version": "p06-3-assessment-proposal-v1", "event": event})
        att = attested.get("attestation", {})
        if (attested.get("status") != "VALIDATED" or attested.get("write_authorized") is not False
                or att.get("event_id") != introduction_id or att.get("observation_id") != action):
            return pending()
        action = str(uuid4())
        native.action(action, "message", text="Lưu kết quả buổi học")
        def check(manifest):
            return exact_first_manifest(manifest, owner=owner, installation=installation,
                resource=resource, session=session, opening_id=opening_id,
                introduction_id=introduction_id, introduction=catalog.introduction,
                lifecycle_policy=lifecycle_policy)
        grant = review_save(native, action, learner_input, private_output, check_manifest=check)
        if grant.get("status") != "REGISTERED":
            return grant
        reference = {"manifest_id": grant["manifest_id"], "manifest_digest": grant["manifest_digest"],
                     "session_id": session}
        if bind_receipts is not None:
            bind_receipts(event_ids)
        precommit = snapshot(reader, session, catalog.key, event_ids)
        if (precommit[:3] != before or any(p["records"] for p in precommit[3:])):
            return pending()
        saved = native.resume_registered()
        if saved.get("fully_saved") is not True:
            return pending()
        after = snapshot(reader, session, catalog.key, event_ids)
        receipts = [p["records"] for p in after[3:]]
        records = after[1]["records"]
        items = after[2]["records"]
        if (after[0]["revision"] != 2 or len(records) != 1 or records[0]["status"] != "active"
                or records[0]["session_id"] != session or len(items) != 1
                or items[0]["found"] is not True or items[0]["entry_key"] != catalog.key
                or items[0]["item"]["first_session_id"] != session
                or any(len(rows) != 1 or rows[0]["event_id"] != eid
                       or rows[0]["committed_revision"] != index
                       or rows[0]["policy_version"] != (lifecycle_policy if index == 1 else POLICY)
                       for index, (rows,eid) in enumerate(zip(receipts,event_ids),1))):
            return pending()
        return {"status": "FIRST_SAVE_VERIFIED", "reference": reference,
                "event_ids": event_ids, "revision": 2}
    except Exception:
        return pending()
