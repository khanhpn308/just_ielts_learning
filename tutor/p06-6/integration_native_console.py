"""P06.6C.3 private local review and receipt lifecycle in synthetic lab."""
import io
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path("tutor/p06-6").resolve()))
from bridge import NativeBridge
from native_console import review_save
from native_capture import capture_encounter
from native_recall import capture_recall

import p03_http as lab
from p06_3_evidence import uid, proposal, event_id
from p06_5_challenge import ChallengeContext


class ScriptedLearner:
    """CI-only learner response, not evidence of real human interaction."""
    def __init__(self, writer, approve, mode="session_end"):
        self.writer = writer
        self.approve = approve
        self.mode = mode

    def readline(self, size):
        assert size == 80
        raw, _ = self.writer.getvalue().rsplit("\nType ", 1)
        preview = json.loads(raw)
        assert preview["manifest"]["mode"] == self.mode
        return "APPROVE " + preview["proposal_digest"] + "\n" if self.approve else "DECLINE\n"


def main():
    c = ChallengeContext()
    session = c.sessions[0]
    bridge = NativeBridge(c.interaction(session), session)

    def counts():
        return lab.sql(f"select count(*) from ielts_p065_private.manifests where session_id='{session}';"
                       f"select count(*) from learner_private.learning_events where session_id='{session}';")

    def status():
        return lab.sql(f"select status from learner_private.study_sessions where session_id='{session}'")

    initial = counts()
    capture_display = io.StringIO()

    class ScriptedEncounter:
        """CI-only response after verifying the exact displayed pinned item."""
        def readline(self, size):
            assert size == 16
            displayed = json.loads(capture_display.getvalue().split("\nType ")[0])
            assert displayed == {"expression": c.catalog.expression,
                                 "meaning_vi": c.catalog.introduction["meaning_vi"]}
            return "SEEN\n"

    captured = capture_encounter(bridge, ScriptedEncounter(), capture_display,
                                 introduction=c.intro_event_id)
    assert captured["status"] == "OBSERVED"
    obs = captured["observation"]
    rev = int(lab.state(c.owner).split(":")[0])
    payload = {"entry_key": c.catalog.key, "evidence_type": "authored-reencounter"}
    validated = bridge.validate_current(proposal(obs, "ITEM_REENCOUNTERED", payload, rev))
    lab.check("private encounter acknowledgement yields qualified re-encounter, not a committed event",
              validated["status"] == "VALIDATED" and counts() == initial)
    learning_id = event_id(obs["observation_id"])
    action = uid()
    bridge.action(action, "message", text="End the session")
    writer = io.StringIO()
    rejected = review_save(bridge, action, ScriptedLearner(writer, False), writer)
    lab.check("native decline creates no new manifest or learning event",
              rejected["status"] == "REJECTED" and counts() == initial and status() == "active")

    writer = io.StringIO()
    granted = review_save(bridge, action, ScriptedLearner(writer, True), writer)
    lab.check("native exact review approval registers but does not close",
              granted["status"] == "REGISTERED" and status() == "active")
    before_execution = counts()
    assert before_execution != initial
    assert lab.sql(f"select count(*) from learner_private.learning_events where event_id='{learning_id}'") == "0"

    fresh = NativeBridge(c.interaction(session), session)
    assert fresh.resume_registered()["code"] == "EXACT_REFERENCE_REQUIRED"
    selected = fresh.select_registered(granted["manifest_id"], granted["manifest_digest"])
    lab.check("restart selection is read only",
              selected["code"] == "NEXT_CHUNK_REQUIRED" and selected["committed_chunks"] == 0
              and counts() == before_execution)
    receipt = fresh.resume_registered()
    lab.check("separate native execution verifies closure", receipt["status"] == "CLOSED_VERIFIED"
              and status() == "closed" and receipt["receipts"])
    lab.check("exact acknowledged encounter committed once after separate approval and execution",
              lab.sql(f"select count(*) from learner_private.learning_events where event_id='{learning_id}'") == "1")
    committed = counts()
    again = fresh.resume_registered()
    recovered = NativeBridge(c.interaction(session), session).recover_closed()
    lab.check("retry and restart preserve exact receipt without duplicate learning events",
              again["status"] == recovered["status"] == "CLOSED_VERIFIED"
              and again["receipts"] == recovered["receipts"] == receipt["receipts"]
              and counts() == committed)


def qualify_recall():
    c = ChallengeContext()
    # Separate synthetic sessions/interaction instances, no teaching in the
    # active recall bridge. This is not evidence of real-world independence.
    for session, answer, hinted, outcome in zip(
            c.sessions, (c.catalog.expression, c.catalog.expression, "không nhớ", "unsupported answer"),
            (False, True, False, False), ("recalled", "assisted", "failed", None)):
        bridge = NativeBridge(c.interaction(session), session)
        display = io.StringIO()
        before = lab.sql(f"select count(*) from learner_private.learning_events where session_id='{session}'")
        revision = int(lab.state(c.owner).split(":")[0])

        class ScriptedRecall:
            def readline(self, size):
                assert size == 1002
                shown = json.loads(display.getvalue().split("\nEnter ")[0])
                assert shown["prompt"].startswith(c.catalog.prompt)
                assert c.catalog.expression.casefold() not in shown["prompt"].casefold()
                assert shown["mode"] == ("assisted" if hinted else "independent")
                return answer + "\n"

        result = capture_recall(bridge, ScriptedRecall(), display, catalog=c.catalog,
                                introduction=c.intro_event_id, revision=revision, hinted=hinted)
        lab.check("recall capture commits no learning event before consent",
                  lab.sql(f"select count(*) from learner_private.learning_events where session_id='{session}'") == before)
        if outcome is None:
            lab.check("unsupported answer remains pending, no false grade", result["status"] == "PENDING")
            continue
        lab.check("exact recall evidence " + outcome,
                  result["status"] == "VALIDATED" and result["outcome"] == outcome
                  and result["write_authorized"] is False)
        assert bridge.action(uid(), "leave", exercise_id=result["exercise_id"])["status"] == "EXERCISE_LEFT"
        action = uid()
        bridge.action(action, "message", text="End the session")
        writer = io.StringIO()
        declined = review_save(bridge, action, ScriptedLearner(writer, False), writer)
        assert declined["status"] == "REJECTED"
        preview = json.loads(writer.getvalue().rsplit("\nType ", 1)[0])
        events = [e for batch in preview["manifest"]["batches"] for e in batch["document"]["events"]]
        event = next(e for e in events if e["event_id"] == result["attestation"]["event_id"])
        lab.check("review contains exact qualified assessment " + outcome,
                  event["event_type"] == "ITEM_ASSESSED" and event["payload"]["outcome"] == outcome
                  and lab.sql(f"select count(*) from learner_private.learning_events where session_id='{session}'") == before)


def qualify_manual_save():
    c = ChallengeContext()
    session = c.sessions[0]
    bridge = NativeBridge(c.interaction(session), session)

    def state():
        return lab.sql(f"select count(*) from learner_private.learning_events where session_id='{session}';"
                       f"select count(*) from ielts_p065_private.manifests where session_id='{session}';"
                       f"select status from learner_private.study_sessions where session_id='{session}'")

    initial = state()
    presented = bridge.action(uid(), "present")
    obs = bridge.action(uid(), "encounter", exercise_id=presented["exercise_id"],
                        introduction=c.intro_event_id)["observation"]
    revision = int(lab.state(c.owner).split(":")[0])
    assert bridge.validate_current(proposal(obs, "ITEM_REENCOUNTERED", {
        "entry_key": c.catalog.key, "evidence_type": "authored-reencounter"}, revision))["status"] == "VALIDATED"
    learning_id = event_id(obs["observation_id"])
    action = uid()
    bridge.action(action, "message", text="Lưu kết quả buổi học")
    writer = io.StringIO()
    assert review_save(bridge, action, ScriptedLearner(writer, False, "manual"), writer)["status"] == "REJECTED"
    preview = json.loads(writer.getvalue().rsplit("\nType ", 1)[0])
    manifest = preview["manifest"]
    assert manifest["operation"] == "append_observations" and manifest["required_event_ids"] == [learning_id]
    assert manifest["consent_basis"] == "explicit" and manifest["close_event_id"] is None
    lab.check("Vietnamese manual save displays exact evidence without closure or write", state() == initial)
    lab.check("declined preview cannot later authorize", bridge.confirm_save(uid(), preview["proposal_digest"],
                                                                             approved=True)["status"] == "REJECTED"
              and state() == initial)

    stale = bridge.prepare_save(action)
    changed = uid()
    bridge.action(changed, "message", text="Kết thúc buổi học")
    replacement = bridge.prepare_save(changed)
    assert stale["proposal_digest"] != replacement["proposal_digest"]
    lab.check("replaced manifest rejects old digest without registration",
              bridge.confirm_save(uid(), stale["proposal_digest"], approved=True)["status"] == "REJECTED"
              and state() == initial)

    action = uid()
    bridge.action(action, "message", text="Lưu kết quả buổi học")
    writer = io.StringIO()
    granted = review_save(bridge, action, ScriptedLearner(writer, True, "manual"), writer)
    assert granted["status"] == "REGISTERED"
    accepted = json.loads(writer.getvalue().rsplit("\nType ", 1)[0])
    registered = state()
    lab.check("manual approval registers only, no learning event yet",
              registered != initial
              and lab.sql(f"select count(*) from learner_private.learning_events where event_id='{learning_id}'") == "0")
    lab.check("repeated approval does not register another manifest",
              bridge.confirm_save(uid(), accepted["proposal_digest"], approved=True)["status"] == "REJECTED"
              and state() == registered)
    # Execution deliberately excluded from this manual-save gate.


if __name__ == "__main__":
    main()
    qualify_recall()
    qualify_manual_save()
