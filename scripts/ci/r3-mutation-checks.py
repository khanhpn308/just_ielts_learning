"""Targeted SQL mutation controls. No production access or raw learner data."""
import os
from uuid import UUID, uuid5

import p03_http as lab
from p06_3_evidence import uid
from p06_5_challenge import ChallengeContext, challenge_b_manifest_before_activity
from p06_5_submission import chunk, execute

MODE = os.environ["R3_MUTATION_MODE"]


def count(table, session, condition="true"):
    # All identifiers are fixed test constants; session is a synthetic UUID.
    return lab.sql(f"select count(*) from ielts_p065_private.{table} where session_id='{session}' and ({condition})")


def pre_registration(c):
    session = c.sessions[0]
    a = c.interaction(session)
    act = uid()
    a.learner_action(act, "message", text="End the session")
    preview = a.prepare_save(act)
    manifest = preview["manifest"]
    assert manifest["mode"] == "session_end"
    before = execute(c.scope, "list", {"session_id": session})
    activity = execute(c.scope, "activity", {"session_id": session, "id": uid(),
                       "kind": "begin_reading", "exercise_id": uid()})
    assert activity["status"] == "OK"
    now = execute(c.scope, "list", {"session_id": session})
    assert now["activity_revision"] > before["activity_revision"]
    assert count("session_activities", session, "state='COORDINATED'") == "1"
    # Supply current activity metadata to isolate registration, not stale authorization.
    conf_id = uid()
    grant_id = str(uuid5(UUID(conf_id), "p06-4-grant-v1:" + preview["proposal_digest"]))
    result = execute(c.scope, "authorize", {
        "session_id": session, "grant_id": grant_id, "manifest": manifest, "opening": a._opening,
        "action": {"id": manifest["action_id"], "kind": "session_end",
                   **{f: manifest["batches"][0]["document"]["events"][0][f]
                      for f in ("observed_at", "local_date", "timezone", "utc_offset_seconds")}},
        "confirmation": {"id": conf_id, "decision": "approved", "proposal_digest": preview["proposal_digest"]},
        "expected_activity_revision": now["activity_revision"],
        "expected_activity_digest": now["activity_digest"],
    })
    registered = count("manifests", session, f"manifest_id='{grant_id}'")
    granted = lab.sql(f"select count(*) from ielts_p064_private.grants where grant_id='{grant_id}'")
    assert lab.sql(f"select status from learner_private.study_sessions where session_id='{session}'") == "active"
    if MODE == "m1":
        lab.check("M1 registration guard omission admitted unresolved activity",
                  result["status"] == "REGISTERED" and registered == granted == "1")
    else:
        lab.check("M1 baseline registration guard rejected exact request atomically",
                  result["status"] == "PENDING" and result["code"] == "REQUIRED_EVIDENCE_OR_CHECKPOINT_PENDING"
                  and registered == granted == "0")


def qualified_decision(c):
    challenge_b_manifest_before_activity(c)
    session = c.sessions[2]
    a = c.interaction(session)
    preview = a.prepare_activity_reconciliation(uid(), "defer", "LEARNER_CONFIRMED_DEFER")
    assert preview["status"] == "CONFIRMATION_REQUIRED"
    action, proposal = a._reconcile_preview[1:3]
    assert preview["proposal_digest"] != "0" * 64
    assert count("activity_dispositions", session) == "0"
    confirmation = {"id": uid(), "decision": "approved", "proposal_digest": "0" * 64}
    result = execute(c.scope, "reconcile_activity", {"session_id": session, "action": action,
                                                     "proposal": proposal, "confirmation": confirmation})
    recorded = count("activity_dispositions", session, f"confirmation_id='{confirmation['id']}'")
    if MODE == "m2":
        lab.check("M2 wrong digest admitted and persisted unauthorized deferral",
                  result["status"] == "OK" and recorded == "1"
                  and int(count("session_activities", session, "state='QUALIFIED_DEFERRED'")) > 0)
    else:
        lab.check("M2 baseline rejected mismatched confirmation",
                  result["code"] == "CONFIRMATION_MISMATCH" and recorded == "0"
                  and count("session_activities", session, "state='QUALIFIED_DEFERRED'") == "0")


def final_revalidation(c):
    session = c.sessions[6]
    ref, chunks = c.plan(c.interaction(session))
    assert chunks is not None and len(chunks) == 1
    assert chunks[0]["document"]["events"][-1]["event_type"] == "SESSION_CLOSED"
    assert execute(c.scope, "activity", {"session_id": session, "id": uid(),
                   "kind": "begin_reading", "exercise_id": uid()})["status"] == "OK"
    result = execute(c.scope, "execute", chunk(ref, chunks, 0))
    status = lab.sql(f"select status from learner_private.study_sessions where session_id='{session}'")
    # The earlier gate has the same activity/intake/fence conditions. Do not
    # count this case as mutation detection if it blocks before the final guard.
    lab.check("M3 earlier execution gate blocked activity before final closure",
              result["status"] == "PENDING" and result["code"] == "ACTIVITY_RECONCILIATION_REQUIRED"
              and status == "active")
    clean_session = c.sessions[5]
    clean_ref, clean_chunks = c.plan(c.interaction(clean_session))
    assert clean_chunks is not None and len(clean_chunks) == 1
    success = execute(c.scope, "execute", chunk(clean_ref, clean_chunks, 0))
    lab.check("M3 clean closure remains executable", success["status"] == "COMMITTED"
              and lab.sql(f"select status from learner_private.study_sessions where session_id='{clean_session}'") == "closed")
    if MODE == "m3":
        print("MUTATION_OUTCOME M3_MASKED_IN_TESTED_SCENARIO", flush=True)


def main():
    assert MODE in ("baseline", "m1", "m2", "m3")
    c = ChallengeContext()
    for mode, check in (("m1", pre_registration), ("m2", qualified_decision), ("m3", final_revalidation)):
        if MODE in ("baseline", mode):
            check(c)


if __name__ == "__main__":
    main()
