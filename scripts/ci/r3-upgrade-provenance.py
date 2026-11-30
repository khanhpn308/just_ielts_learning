"""Reproduce legacy bare-UUID reconciliation across the exact R2-to-R3 upgrade.

No live systems. The R2 and R3 code and migration are immutable checkpoints.
A successful diagnostic means the defect was reproduced, NOT an acceptance pass.
"""
import importlib.util
from pathlib import Path

import p03_http as lab
import p06_5_submission as p65
from p06_3_evidence import uid


def main():
    s = p65.Scenario()
    session = s.competition
    a = s.interaction(session)
    ref, _ = s.plan(a)
    reading = a.learner_action(uid(), "begin_reading")
    assert reading["status"] == "AWAITING_RESPONSE"

    def failed_observe(scope, operation, body):
        if operation == "observe":
            raise OSError("synthetic pre-commit capture failure")
        return p65.execute(scope, operation, body)

    a.submission = s.submission(transport=failed_observe)
    obs = uid()
    failed = a.learner_action(obs, "submit", text="Synthetic upgrade pending response",
                              exercise_id=reading["exercise_id"])
    assert failed == {"status": "PENDING", "code": "CAPTURE_NOT_DURABLE"}
    target = f"learner_id='{s.owner}' and session_id='{session}'"
    assert lab.sql(f"select count(*) from ielts_p065_private.observed where {target}") == "0"
    assert int(lab.sql(f"select count(*) from ielts_p065_private.activity_fences where {target} and reconciled_at is null")) > 0
    bare = uid()
    retired = s.submission().call("reconcile", ref | {"action_id": bare})
    assert retired["status"] == "CONFLICT" and retired["code"] == "RECONCILED"
    assert lab.sql(f"select status from learner_private.study_sessions where {target}") == "active"
    assert lab.sql(f"select count(*) from ielts_p065_private.activity_fences where {target} and reconciled_at is null") == "0"
    assert lab.sql(f"select count(*) from ielts_p065_private.activity_fences where {target} and action_id='{obs}' and reconciled_by='{bare}'") == "1"
    lab.check("U1 R2 bare UUID retired a real pending capture without closing the session", True)

    # Upgrade the very same synthetic database in one transaction.
    migration = Path(__file__).with_name("_ci_u1_r3.sql").read_text()
    lab.sql("begin;\n" + migration + "\ncommit;")
    assert lab.sql(f"select count(*) from ielts_p065_private.activity_dispositions where {target}") == "0"
    assert lab.sql(f"select state from ielts_p065_private.session_activities where {target} and action_id='{obs}'") == "QUALIFIED_DEFERRED"
    assert lab.sql(f"select disposition_id is null from ielts_p065_private.session_activities where {target} and action_id='{obs}'") == "t"
    lab.check("U1 R3 backfill marked the unqualified legacy capture deferred with no disposition proof", True)

    # Replace only the in-process gateway class with the exact R3 source;
    # use the normal R3 learner interaction and confirmation against upgraded state.
    spec = importlib.util.spec_from_file_location("r3_upgrade_submission", Path(__file__).with_name("_ci_u1_r3_submission.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    p65.Submission = module.Submission
    p65.DurableIngress = module.DurableIngress
    s.client = s.submission()
    fresh = s.interaction(session)
    end = uid()
    fresh.learner_action(end, "message", text="End the session")
    preview = fresh.prepare_save(end)
    assert preview.get("manifest") is not None
    new_ref, _ = s.plan(fresh, end)
    outcome = s.submission().resume(new_ref)
    lab.check("U1 upgraded R3 reported CLOSED_VERIFIED without a qualified disposition",
              outcome["status"] == "CLOSED_VERIFIED" and outcome["code"] == "BATCHES_VERIFIED"
              and lab.sql(f"select status from learner_private.study_sessions where {target}") == "closed"
              and lab.sql(f"select count(*) from ielts_p065_private.observed where {target}") == "0"
              and lab.sql(f"select count(*) from ielts_p065_private.activity_dispositions where {target}") == "0")
    print("U1_OUTCOME REPRODUCED", flush=True)


if __name__ == "__main__":
    main()
