"""P06.6C.3 private local review and receipt lifecycle in synthetic lab."""
import io
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path("tutor/p06-6").resolve()))
from bridge import NativeBridge
from native_console import review_save

import p03_http as lab
from p06_3_evidence import uid
from p06_5_challenge import ChallengeContext


class ScriptedLearner:
    """CI-only learner response, not evidence of real human interaction."""
    def __init__(self, writer, approve):
        self.writer = writer
        self.approve = approve

    def readline(self, size):
        assert size == 80
        raw, _ = self.writer.getvalue().rsplit("\nType ", 1)
        preview = json.loads(raw)
        assert preview["manifest"]["mode"] == "session_end"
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

    fresh = NativeBridge(c.interaction(session), session)
    assert fresh.resume_registered()["code"] == "EXACT_REFERENCE_REQUIRED"
    selected = fresh.select_registered(granted["manifest_id"], granted["manifest_digest"])
    lab.check("restart selection is read only",
              selected["code"] == "NEXT_CHUNK_REQUIRED" and selected["committed_chunks"] == 0
              and counts() == before_execution)
    receipt = fresh.resume_registered()
    lab.check("separate native execution verifies closure", receipt["status"] == "CLOSED_VERIFIED"
              and status() == "closed" and receipt["receipts"])
    committed = counts()
    again = fresh.resume_registered()
    recovered = NativeBridge(c.interaction(session), session).recover_closed()
    lab.check("retry and restart preserve exact receipt without duplicate learning events",
              again["status"] == recovered["status"] == "CLOSED_VERIFIED"
              and again["receipts"] == recovered["receipts"] == receipt["receipts"]
              and counts() == committed)


if __name__ == "__main__":
    main()
