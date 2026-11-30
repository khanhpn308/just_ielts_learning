"""Synthetic integration using the accepted P06.5 lab and real DurableIngress."""
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path("tutor/p06-6").resolve()))
from bridge import NativeBridge
from native_review import render_review

import p03_http as lab
from p06_3_evidence import uid
from p06_5_challenge import ChallengeContext
from p06_5_submission import execute


def main():
    c = ChallengeContext()
    session = c.sessions[0]
    native = NativeBridge(c.interaction(session), session)
    model = native.model_callback()
    reading = native.action(uid(), "begin_reading")
    assert reading["status"] == "AWAITING_RESPONSE" and reading["prompt"]
    assert set(model({"name": "RESUME"})) == {"status"}
    lab.check("bridge model route exposes no source, raw page or action identifiers", True)
    end = uid()
    native.action(end, "message", text="End the session")
    blocked = native.prepare_save(end)
    lab.check("bridge cannot prepare save during protected exercise",
              blocked["status"] == "PENDING" and blocked["code"] == "ASSESSMENT_CONTEXT_ACTIVE")
    native.action(uid(), "leave", exercise_id=reading["exercise_id"])
    end = uid()
    native.action(end, "message", text="End the session")
    preview = native.prepare_save(end)
    assert preview.get("manifest") is not None
    bad = native.confirm_save(uid(), "0" * 64, approved=True)
    lab.check("bridge mismatch returns rejection without closing",
              bad["status"] == "REJECTED" and lab.sql(
                  f"select status from learner_private.study_sessions where session_id='{session}'") == "active")
    preview = native.prepare_save(end)
    assert preview.get("manifest") is not None
    granted = native.confirm_save(uid(), preview["proposal_digest"], approved=True)
    lab.check("bridge exact native preview registers through P06.5",
              granted["status"] == "REGISTERED")
    state = native.resume_registered()
    lab.check("bridge uses authoritative verified closure",
              state["status"] == "CLOSED_VERIFIED" and lab.sql(
                  f"select status from learner_private.study_sessions where session_id='{session}'") == "closed")
    restarted = NativeBridge(c.interaction(session), session)
    recovered = restarted.recover_closed()
    lab.check("fresh reference bridge recovers authoritative closed receipt",
              recovered["status"] == "CLOSED_VERIFIED" and recovered["receipts"] == state["receipts"])


    # Restart with a registered but unexecuted manifest. Selection alone is read-only.
    session2 = c.sessions[1]
    original = NativeBridge(c.interaction(session2), session2)
    end2 = uid()
    original.action(end2, "message", text="End the session")
    review2 = original.prepare_save(end2)
    assert json.loads(render_review(review2)) == review2
    grant2 = original.confirm_save(uid(), review2["proposal_digest"], approved=True)
    assert grant2["status"] == "REGISTERED"
    fresh = NativeBridge(c.interaction(session2), session2)
    assert fresh.resume_registered()["code"] == "EXACT_REFERENCE_REQUIRED"
    assert fresh.select_registered(grant2["manifest_id"], "0" * 64)["code"] == "EXACT_REFERENCE_REQUIRED"
    selected = fresh.select_registered(grant2["manifest_id"], grant2["manifest_digest"])
    lab.check("fresh bridge selects exact unexecuted manifest without executing",
              selected["code"] == "NEXT_CHUNK_REQUIRED" and selected["committed_chunks"] == 0
              and lab.sql(f"select status from learner_private.study_sessions where session_id='{session2}'") == "active")
    lab.check("native explicit resume commits selected registered closure",
              fresh.resume_registered()["status"] == "CLOSED_VERIFIED")

    # Qualified reconciliation retires a selected plan without closing the session.
    session3 = c.sessions[2]
    ref3, chunks3 = c.plan(c.interaction(session3))
    assert chunks3 is not None
    native3 = NativeBridge(c.interaction(session3), session3)
    assert native3.select_registered(ref3["manifest_id"], ref3["manifest_digest"])["code"] == "NEXT_CHUNK_REQUIRED"
    retirement = native3.prepare_manifest_reconciliation(uid())
    assert retirement["status"] == "CONFIRMATION_REQUIRED" and render_review(retirement)
    assert native3.confirm_reconciliation("activity", uid(), retirement["proposal_digest"], approved=True)["status"] == "REJECTED"
    retirement = native3.prepare_manifest_reconciliation(uid())
    retired = native3.confirm_reconciliation("manifest", uid(), retirement["proposal_digest"], approved=True)
    lab.check("native manifest reconciliation retires exact plan without closing",
              retired["code"] == "RECONCILED" and native3.resume_registered()["code"] == "EXACT_REFERENCE_REQUIRED"
              and lab.sql(f"select status from learner_private.study_sessions where session_id='{session3}'") == "active")

    # A failed capture remains durable pending work until the learner qualifies a disposition.
    session4 = c.sessions[3]
    def fail_observe(scope, operation, body):
        if operation == "observe":
            raise OSError("synthetic observe unavailable")
        return execute(scope, operation, body)
    native4 = NativeBridge(c.interaction(session4, transport=fail_observe), session4)
    ex = native4.action(uid(), "begin_reading")
    obs = uid()
    failure = native4.action(obs, "submit", text="Synthetic response", exercise_id=ex["exercise_id"])
    assert failure["code"] == "CAPTURE_NOT_DURABLE"
    native4.action(uid(), "leave", exercise_id=ex["exercise_id"])
    native4 = NativeBridge(c.interaction(session4), session4)
    pending = native4.list_registered()["pending_activities"]
    selected_activity = next(row["activity_id"] for row in pending if row["action_id"] == obs)
    rec = native4.prepare_activity_reconciliation(uid(), "defer", "LEARNER_CONFIRMED_DEFER",
                                                 activity_ids=[selected_activity])
    assert rec["status"] == "CONFIRMATION_REQUIRED" and render_review(rec)
    accepted = native4.confirm_reconciliation("activity", uid(), rec["proposal_digest"], approved=True)
    lab.check("native exact activity reconciliation preserves qualified disposition",
              accepted["status"] == "OK" and accepted["disposition"] == "defer")
    settings = NativeBridge(c.interaction(c.sessions[4]), c.sessions[4], settings=c.settings)
    assert settings.settings_action("enable", uid())["auto_save"] is True
    lab.check("separate native settings delegates consent state and disable",
              settings.settings_action("state")["auto_save"] is True
              and settings.settings_action("disable", uid())["auto_save"] is False)


if __name__ == "__main__":
    main()
