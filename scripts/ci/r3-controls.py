"""Paired behavioral controls for two previously reproduced recovery defects.

Only synthetic fixtures in the original disposable P06.5 lab are used.
A setup exception or unrelated assertion is a failed control, not detection.
"""
import os

import p03_http as lab
import p06_5_submission as p65
from p06_3_evidence import uid


def main():
    mode = os.environ["R3_CONTROL_MODE"]
    assert mode in ("baseline", "fixed")
    s = p65.Scenario()

    # Control 1: begin activity before another interaction prepares closure.
    a = s.interaction(s.fenced)
    b = s.interaction(s.fenced)
    reading = a.learner_action(uid(), "begin_reading")
    assert reading["status"] == "AWAITING_RESPONSE"
    act = uid()
    b.learner_action(act, "message", text="End the session")
    preview = b.prepare_save(act)
    if mode == "baseline":
        assert preview.get("manifest")
        ref, _ = s.plan(b, act)
    else:
        assert preview["status"] == "PENDING"
        assert preview["reason"] == "ACTIVITY_RECONCILIATION_REQUIRED"
        assert preview["manifest"] is None

    def unavailable(scope, operation, body):
        if operation in ("activity", "observe"):
            raise OSError("synthetic unavailable capture")
        return p65.execute(scope, operation, body)

    a.submission = s.submission(transport=unavailable)
    obs = uid()
    failed = a.learner_action(obs, "submit", text="Synthetic control response",
                              exercise_id=reading["exercise_id"])
    assert failed == {"status": "PENDING", "code": "ACTIVITY_NOT_DURABLE"}
    assert lab.sql("select count(*) from ielts_p065_private.observed "
                   f"where session_id='{s.fenced}' and observation_id='{obs}'") == "0"
    if mode == "baseline":
        outcome = s.submission().resume(ref)
        lab.check("R2 control 1 reproduces premature closure",
                  outcome["status"] == "CLOSED_VERIFIED" and outcome["code"] == "BATCHES_VERIFIED"
                  and lab.sql(f"select status from learner_private.study_sessions where session_id='{s.fenced}'") == "closed")
    else:
        restarted = s.interaction(s.fenced)
        end = uid()
        restarted.learner_action(end, "message", text="End the session")
        after = restarted.prepare_save(end)
        lab.check("R3 control 1 preserves open activity across restart",
                  after["status"] == "PENDING" and after["reason"] == "ACTIVITY_RECONCILIATION_REQUIRED"
                  and after["manifest"] is None
                  and lab.sql(f"select status from learner_private.study_sessions where session_id='{s.fenced}'") == "active")

    # Control 2: same authorized plan, failed capture and unqualified retirement.
    a = s.interaction(s.competition)
    ref, _ = s.plan(a)
    reading = a.learner_action(uid(), "begin_reading")
    assert reading["status"] == "AWAITING_RESPONSE"

    def failed_observe(scope, operation, body):
        if operation == "observe":
            raise OSError("synthetic pre-commit capture failure")
        return p65.execute(scope, operation, body)

    a.submission = s.submission(transport=failed_observe)
    obs = uid()
    failed = a.learner_action(obs, "submit", text="Synthetic pending response",
                              exercise_id=reading["exercise_id"])
    assert failed == {"status": "PENDING", "code": "CAPTURE_NOT_DURABLE"}
    assert lab.sql("select count(*) from ielts_p065_private.observed "
                   f"where session_id='{s.competition}' and observation_id='{obs}'") == "0"
    restarted = s.submission()
    result = restarted.call("reconcile", ref | {"action_id": uid()})
    fresh = s.interaction(s.competition)
    end = uid()
    fresh.learner_action(end, "message", text="End the session")
    preview = fresh.prepare_save(end)
    if mode == "baseline":
        assert result["status"] == "CONFLICT" and result["code"] == "RECONCILED"
        assert preview.get("manifest")
        replacement, _ = s.plan(fresh, end)
        outcome = s.submission().resume(replacement)
        lab.check("R2 control 2 reproduces unqualified loss of pending work",
                  outcome["status"] == "CLOSED_VERIFIED" and outcome["code"] == "BATCHES_VERIFIED"
                  and lab.sql(f"select status from learner_private.study_sessions where session_id='{s.competition}'") == "closed")
    else:
        lab.check("R3 control 2 rejects unqualified disposition and preserves pending work",
                  result["code"] == "INVALID_REQUEST"
                  and preview["status"] == "PENDING" and preview["reason"] == "ACTIVITY_RECONCILIATION_REQUIRED"
                  and preview["manifest"] is None
                  and lab.sql(f"select status from learner_private.study_sessions where session_id='{s.competition}'") == "active")


if __name__ == "__main__":
    main()
