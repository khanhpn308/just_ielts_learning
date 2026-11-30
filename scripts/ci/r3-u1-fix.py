"""Validate U1 corrective candidate on synthetic, isolated upgrade fixtures."""
import importlib.util
import os
import subprocess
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

    mode = os.environ["R3_CONTROL_MODE"]
    assert mode in ("upgrade-fix-open", "upgrade-fix-closed")
    if mode == "upgrade-fix-closed":
        fresh_r2 = s.interaction(session)
        end_r2 = uid()
        fresh_r2.learner_action(end_r2, "message", text="End the session")
        closed_ref, _ = s.plan(fresh_r2, end_r2)
        assert s.submission().resume(closed_ref)["status"] == "CLOSED_VERIFIED"

    # Upgrade the very same synthetic database in one transaction.
    migration = Path(__file__).with_name("_ci_u1_r3.sql").read_text()
    lab.sql("begin;\n" + migration + "\ncommit;")
    assert lab.sql(f"select count(*) from ielts_p065_private.activity_dispositions where {target}") == "0"
    assert lab.sql(f"select state from ielts_p065_private.session_activities where {target} and action_id='{obs}'") == "QUALIFIED_DEFERRED"
    assert lab.sql(f"select disposition_id is null from ielts_p065_private.session_activities where {target} and action_id='{obs}'") == "t"
    lab.check("U1 R3 backfill marked the unqualified legacy capture deferred with no disposition proof", True)

    # Apply the candidate to the same upgraded lab, preserving historical state.
    candidate = Path(__file__).with_name("_ci_u1_fix.sql").read_text()
    historical = ("select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)::text),'[]')::text from ")
    tables = ("learner_private.learning_events", "learner_private.submission_batches",
              "learner_private.study_sessions", "ielts_p064_private.grants",
              "ielts_p065_private.manifests", "ielts_p065_private.progress",
              "ielts_p065_private.activity_fences", "ielts_p065_private.observed",
              "ielts_p065_private.stops")
    def history():
        return lab.sql(";".join(historical + name + " t" for name in tables))
    before_history = history()
    revision = lab.sql(f"select activity_revision,intake_revision from ielts_p065_private.session_states where {target}")
    if mode == "upgrade-fix-closed":
        result = subprocess.run(lab.psql, input="begin;\n" + candidate + "\ncommit;",
                                text=True, capture_output=True, timeout=20)
        lab.check("U1 corrective candidate refuses ambiguous closed history atomically",
                  result.returncode != 0 and "U1_CLOSED_HISTORY_REVIEW_REQUIRED" in result.stderr
                  and history() == before_history
                  and lab.sql(f"select activity_revision,intake_revision from ielts_p065_private.session_states where {target}") == revision
                  and lab.sql(f"select state from ielts_p065_private.session_activities where {target} and action_id='{obs}'") == "QUALIFIED_DEFERRED")
        return

    lab.sql("begin;\n" + candidate + "\ncommit;")
    after_revision = lab.sql(f"select activity_revision,intake_revision from ielts_p065_private.session_states where {target}")
    assert tuple(map(int, after_revision.split("|"))) == tuple(int(v) + 1 for v in revision.split("|"))
    lab.check("U1 restores pending work without changing canonical or historical records",
              history() == before_history
              and lab.sql(f"select state from ielts_p065_private.session_activities where {target} and action_id='{obs}'") == "CAPTURE_PENDING"
              and lab.sql(f"select count(*) from ielts_p065_private.activity_dispositions where {target}") == "0")
    lab.sql("begin;\n" + candidate + "\ncommit;")
    lab.check("U1 reapplication is idempotent",
              history() == before_history and lab.sql(f"select activity_revision,intake_revision from ielts_p065_private.session_states where {target}") == after_revision)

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
    lab.check("U1 fresh R3 closure remains pending until an actual qualified decision",
              preview["status"] == "PENDING" and preview["reason"] == "ACTIVITY_RECONCILIATION_REQUIRED"
              and preview["manifest"] is None and history() == before_history)
    disposition = fresh.prepare_activity_reconciliation(uid(), "defer", "LEARNER_CONFIRMED_LEGACY_DEFER")
    assert disposition["status"] == "CONFIRMATION_REQUIRED"
    assert obs in disposition["proposal"]["activity_ids"]
    confirmed = fresh.confirm_activity_reconciliation(uid(), disposition["proposal_digest"], approved=True)
    assert confirmed["status"] == "OK" and confirmed["disposition"] == "defer"
    assert lab.sql(f"select count(*) from ielts_p065_private.session_activities a join ielts_p065_private.activity_dispositions d using (learner_id,disposition_id) "
                   f"where a.session_id='{session}' and a.action_id='{obs}' and a.state='QUALIFIED_DEFERRED' and d.disposition='defer'") == "1"
    # Confirming a real decision may permit a fresh exact closure. It may not
    # add a fabricated observation or overwrite the original legacy fence.
    end2 = uid()
    fresh.learner_action(end2, "message", text="End the session")
    new_ref, _ = s.plan(fresh, end2)
    outcome = s.submission().resume(new_ref)
    lab.check("U1 qualified deferral permits verified closure without fabricated observation",
              outcome["status"] == "CLOSED_VERIFIED"
              and lab.sql(f"select count(*) from ielts_p065_private.observed where {target}") == "0"
              and lab.sql(f"select count(*) from ielts_p065_private.activity_fences where {target} and action_id='{obs}' and reconciled_by='{bare}'") == "1")


if __name__ == "__main__":
    main()
