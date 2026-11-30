"""Synthetic integration using the accepted P06.5 lab and real DurableIngress."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path("tutor/p06-6").resolve()))
from bridge import NativeBridge

import p03_http as lab
from p06_3_evidence import uid
from p06_5_challenge import ChallengeContext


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


if __name__ == "__main__":
    main()
