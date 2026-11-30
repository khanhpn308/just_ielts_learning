"""Read the actual committed native save using pinned Codex app-server, synthetic only."""
import io
import json
from pathlib import Path
import traceback
import sys
import time

sys.path.insert(0, str(Path("tutor/p06-6").resolve()))
sys.path.insert(0, str(Path("scripts/ci").resolve()))
from bridge import NativeBridge
from native_console import review_save
from integration_native_console import ScriptedLearner
from p066_codex_readback_client import connected, verify
from p066_gemini_client import verify_gemini

import p06_1_mcp as fixture
from p06_3_evidence import uid, proposal, event_id
from p06_5_challenge import ChallengeContext

lab = fixture.lab


def main():
    print("CONTROL_PHASE readback_context", flush=True)
    c = ChallengeContext()
    session = c.sessions[0]
    bridge = NativeBridge(c.interaction(session), session)
    print("CONTROL_PHASE readback_capture", flush=True)
    presented = bridge.action(uid(), "present")
    captured = bridge.action(uid(), "encounter", exercise_id=presented["exercise_id"],
                             introduction=c.intro_event_id)["observation"]
    # ChallengeContext has already opened the session. No SESSION_OPENED predecessor.
    rev = int(lab.state(c.owner).split(":")[0])
    payload = {"entry_key": c.catalog.key, "evidence_type": "authored-reencounter"}
    validated = bridge.validate_current(proposal(captured, "ITEM_REENCOUNTERED", payload, rev))
    assert validated["status"] == "VALIDATED"
    learning_id = event_id(captured["observation_id"])

    print("CONTROL_PHASE readback_decline", flush=True)
    action = uid()
    bridge.action(action, "message", text="End the session")
    writer = io.StringIO()
    declined = review_save(bridge, action, ScriptedLearner(writer, False), writer)
    assert declined["status"] == "REJECTED"
    preview = json.loads(writer.getvalue().rsplit("\nType ", 1)[0])
    events = [event for batch in preview["manifest"]["batches"] for event in batch["document"]["events"]]
    assert any(event["event_id"] == learning_id and event["event_type"] == "ITEM_REENCOUNTERED" for event in events)
    close_ids = [event["event_id"] for event in events if event["event_type"] == "SESSION_CLOSED"]
    assert len(close_ids) == 1
    close_id = close_ids[0]
    requests = [
        ("profile", "get_my_profile", {}),
        ("session", "get_session_summary", {"filters": {"session_id": session}}),
        ("learning", "get_event_receipt", {"filters": {"event_id": learning_id}}),
        ("closure", "get_event_receipt", {"filters": {"event_id": close_id}}),
        ("item", "get_item_state", {"filters": {"entry_keys": [c.catalog.key]}}),
    ]
    for _ in range(40):
        try:
            if fixture.p05.direct(c.bearer, fixture.p05.document("get_my_profile"))[0] == 200:
                break
        except OSError:
            pass
        time.sleep(.25)
    print("CONTROL_PHASE readback_mcp_start", flush=True)
    with fixture.serve(fixture.mcp.Server(0)) as port:
        client = fixture.Client(port, c.bearer).ready()
        with connected(client) as held_read:
            before_hash = fixture.p05.history_hash()
            print("CONTROL_PHASE readback_before", flush=True)
            before = verify(client, requests)
            held_before = held_read(requests)
            lab.check("Gemini core matches Codex before approval", verify_gemini(client, requests, cli_check=True) == before)
            lab.check("held Codex thread matches fresh client before save", held_before == before)
            lab.check("Codex sees active session and neither pending event before approval",
                      before["session"]["records"][0]["status"] == "active"
                      and before["learning"]["records"] == before["closure"]["records"] == []
                      and fixture.p05.history_hash() == before_hash)

            print("CONTROL_PHASE readback_approve", flush=True)
            writer = io.StringIO()
            grant = review_save(bridge, action, ScriptedLearner(writer, True), writer)
            assert grant["status"] == "REGISTERED"
            approved_preview = json.loads(writer.getvalue().rsplit("\nType ", 1)[0])
            assert approved_preview["proposal_digest"] == preview["proposal_digest"]
            registered_hash = fixture.p05.history_hash()
            print("CONTROL_PHASE readback_registered", flush=True)
            registered = verify(client, requests)
            lab.check("Gemini core matches Codex after registration", verify_gemini(client, requests) == registered)
            lab.check("held Codex thread sees no commit after registration", held_read(requests) == registered)
            lab.check("Codex still sees no new receipts before explicit execution",
                      registered == before and registered_hash == before_hash
                      and fixture.p05.history_hash() == registered_hash)

            print("CONTROL_PHASE readback_execute", flush=True)
            fresh = NativeBridge(c.interaction(session), session)
            selected = fresh.select_registered(grant["manifest_id"], grant["manifest_digest"])
            assert selected["code"] == "NEXT_CHUNK_REQUIRED"
            saved = fresh.resume_registered()
            assert saved["status"] == "CLOSED_VERIFIED"
            committed_hash = fixture.p05.history_hash()
            print("CONTROL_PHASE readback_after", flush=True)
            after = verify(client, requests)
            lab.check("Gemini core matches Codex after execution", verify_gemini(client, requests) == after)
            lab.check("same held Codex thread sees committed state without restart", held_read(requests) == after)
            lab.check("fresh Codex app-server reads closed checkpoint and committed learning and closure receipts",
                      after["session"]["records"][0]["status"] == "closed"
                      and len(after["learning"]["records"]) == len(after["closure"]["records"]) == 1
                      and after["learning"]["records"][0]["event_id"] == learning_id
                      and after["closure"]["records"][0]["event_id"] == close_id
                      and after["learning"]["records"] == [lab.get_receipt(learning_id, c.bearer)[1]]
                      and after["closure"]["records"] == [lab.get_receipt(close_id, c.bearer)[1]]
                      and after["session"]["revision"] > before["session"]["revision"]
                      and after["item"]["revision"] == after["session"]["revision"]
                      and committed_hash != before_hash
                      and fixture.p05.history_hash() == committed_hash)
            print("CONTROL_PHASE readback_retry", flush=True)
            lab.check("native retry preserves same verified receipts and canonical history",
                      fresh.resume_registered()["receipts"] == saved["receipts"]
                      and NativeBridge(c.interaction(session), session).recover_closed()["receipts"] == saved["receipts"]
                      and fixture.p05.history_hash() == committed_hash)
        print("CONTROL_PHASE readback_foreign", flush=True)
        foreign = fixture.Client(port, c.foreign).ready()
        isolated = verify(foreign, requests[1:4])
        lab.check("Gemini core matches scoped foreign reads", verify_gemini(foreign, requests[1:4]) == isolated)
        lab.check("other synthetic learner sees no saved session or receipts",
                  all(value["records"] == [] for value in isolated.values())
                  and fixture.p05.history_hash() == committed_hash)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # CI publishes only whitelisted phase and numeric source line, never values.
        frames = traceback.extract_tb(exc.__traceback__)
        for frame in frames:
            if Path(frame.filename).name in ("_ci_p066_readback.py", "p066_codex_readback_client.py", "p066_gemini_client.py"):
                print(f"READBACK_TEST_LINE {Path(frame.filename).name}:{frame.lineno}", flush=True)
        raise
