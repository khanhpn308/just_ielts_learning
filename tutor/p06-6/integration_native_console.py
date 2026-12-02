"""P06.6C.3 private local review and receipt lifecycle in synthetic lab."""
import io
import json
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path("tutor/p06-6").resolve()))
from bridge import NativeBridge
from native_console import review_save
from save_orchestration import register_save, resume_save
from datetime import datetime, timezone
from session_recovery import Recovery, OPERATIONS
from native_capture import capture_encounter
from native_recall import capture_recall
from native_first_save import first_save, recover_first_save

import p03_http as lab
from p06_3_evidence import uid, proposal, event_id
from p06_5_challenge import ChallengeContext
from p06_5_submission import execute
import p05_http as p05
from retrieval import Reader, Query, contract, same_snapshot
from routing import Context, SessionRef, route_turn
from feedback import AssessmentMode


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


def qualify_save_readback():
    """Real disposable P06.5 transactions and authenticated P05 readback."""
    c = ChallengeContext()
    session = c.sessions[0]
    bridge = NativeBridge(c.interaction(session), session)
    for _ in range(40):
        try:
            if p05.direct(c.bearer, p05.document("get_my_profile"))[0] == 200:
                break
        except OSError:
            pass
        time.sleep(.25)
    else:
        raise RuntimeError("P05 lab unavailable")

    def read_client(bearer):
        def call(operation, args):
            code, data = p05.direct(bearer, contract.request_for(operation, args))
            if code != 200:
                raise ValueError("read unavailable")
            return data
        return Reader(call)

    reader = read_client(c.bearer)
    def query_set(reader, event):
        pages = [
            reader.first(Query.build("get_my_profile")),
            reader.first(Query.build("get_session_summary", {"session_id": session})),
            reader.first(Query.build("get_event_receipt", {"event_id": event})),
            reader.first(Query.build("get_item_state", {"entry_keys": [c.catalog.key]})),
            reader.first(Query.build("get_review_history", {"entry_keys": [c.catalog.key],
                                                            "session_id": session}, 10)),
        ]
        same_snapshot(pages)
        return [page.data for page in pages]

    initial_hash = p05.history_hash()
    captured = capture_recall(bridge, io.StringIO(c.catalog.expression + "\n"), io.StringIO(),
                              catalog=c.catalog, introduction=c.intro_event_id,
                              revision=int(lab.state(c.owner).split(":")[0]))
    assert captured["status"] == "VALIDATED" and captured["outcome"] == "recalled"
    event = captured["attestation"]["event_id"]
    assert bridge.action(uid(), "leave", exercise_id=captured["exercise_id"])["status"] == "EXERCISE_LEFT"
    before = query_set(reader, event)
    lab.check("qualified recall still absent from committed P05 receipt and history",
              before[2]["records"] == before[4]["records"] == [] and p05.history_hash() == initial_hash)
    action = uid()
    bridge.action(action, "message", text="Lưu kết quả buổi học")
    writer = io.StringIO()
    declined = register_save(bridge, session, action, ScriptedLearner(writer, False, "manual"), writer)
    lab.check("orchestrator decline leaves ledger unchanged",
              declined["status"] == "REJECTED" and p05.history_hash() == initial_hash)
    writer = io.StringIO()
    granted = register_save(bridge, session, action, ScriptedLearner(writer, True, "manual"), writer)
    assert granted["status"] == "REGISTERED"
    reference = granted["reference"]
    manifest = granted["reviewed_manifest"]
    lab.check("manual registration alone leaves all P05 learning projections unchanged",
              query_set(reader, event) == before and p05.history_hash() == initial_hash)

    # Inject a lost response AFTER the actual committed lab transaction.
    # The trusted engine must verify the receipt, not execute blindly again.
    attempts = []
    def lost_response(scope, operation, body):
        result = execute(scope, operation, body)
        if operation == "execute":
            attempts.append(body["chunk"])
            if len(attempts) == 1:
                assert result["status"] == "COMMITTED"
                raise TimeoutError("synthetic post-commit response loss")
        return result

    fresh = NativeBridge(c.interaction(session, transport=lost_response), session)
    assert fresh.resume_registered()["code"] == "EXACT_REFERENCE_REQUIRED"
    selected = fresh.select_registered(reference["manifest_id"], reference["manifest_digest"])
    assert selected["code"] == "NEXT_CHUNK_REQUIRED" and selected["committed_chunks"] == 0
    assert p05.history_hash() == initial_hash
    pending = resume_save(fresh, reader, reference, manifest)
    lab.check("orchestrator default read-only leaves registration unexecuted",
              pending["code"] == "NEXT_CHUNK_REQUIRED" and attempts == []
              and p05.history_hash() == initial_hash)
    verified = resume_save(fresh, reader, reference, manifest, execute=True)
    lab.check("orchestrator verifies actual authenticated ledger receipt after response loss",
              verified["status"] == "SAVE_VERIFIED" and len(verified["receipts"]) == 1
              and verified["receipts"][0]["event_id"] == event and attempts == [0])
    saved = fresh.resume_registered()
    lab.check("post-commit timeout recovered by authoritative receipt without repeated execution",
              saved["fully_saved"] is True and saved["checkpoint"]["status"] == "active"
              and saved["receipts"] and attempts == [0])
    committed_hash = p05.history_hash()
    after = query_set(reader, event)
    assert len(after[2]["records"]) == len(after[4]["records"]) == 1
    review = after[4]["records"][0]
    srs = after[3]["records"][0]["srs"]
    lab.check("committed assessment receipt and SRS projection agree with review history",
              after[2]["records"] == [lab.get_receipt(event, c.bearer)[1]]
              and review["event_id"] == event and review["outcome"] == "recalled"
              and srs["supported_schedule"] is True and srs["last_outcome"] == review["outcome"]
              and srs["review_stage"] == review["new_stage"] and srs["next_review_date"] == review["new_due"]
              and after[0]["revision"] == before[0]["revision"] + 1
              and after[1]["records"][0]["status"] == "active"
              and committed_hash != initial_hash)
    lab.check("repeat execution returns exact receipt without new event",
              fresh.resume_registered()["receipts"] == saved["receipts"]
              and attempts == [0] and p05.history_hash() == committed_hash)

    repeated = resume_save(fresh, reader, reference, manifest, execute=True)
    lab.check("orchestrator exact duplicate returns same verified receipts",
              repeated == verified and attempts == [0] and p05.history_hash() == committed_hash)

    tampered = dict(manifest, initial_owner_revision=manifest["initial_owner_revision"] + 1)
    denied = resume_save(fresh, reader, reference, tampered, execute=True)
    lab.check("orchestrator changed manifest cannot select or execute",
              denied["code"] == "EXACT_REFERENCE_REQUIRED" and attempts == [0])

    class MissingReceipt:
        def first(self, query):
            page = reader.first(query)
            return type(page)(page.query, page.calls, dict(page.data, records=[]))

    unread = resume_save(fresh, MissingReceipt(), reference, manifest, execute=True)
    lab.check("orchestrator missing receipt never claims save and never reexecutes",
              unread["status"] == "PENDING" and unread["code"] == "RECEIPT_MISMATCH"
              and attempts == [0] and p05.history_hash() == committed_hash)

    class StaleReference:
        def select_registered(self, manifest_id, manifest_digest):
            return {"status": "CONFLICT", "code": "REVISION_CHANGED", "fully_saved": False}

        def resume_registered(self):
            raise AssertionError("stale selection must not execute")

    stale = resume_save(StaleReference(), reader, reference, manifest, execute=True)
    lab.check("orchestrator propagates stale revision for reconciliation without execution",
              stale["status"] == "CONFLICT" and stale["code"] == "REVISION_CHANGED"
              and p05.history_hash() == committed_hash)
    restarted = NativeBridge(c.interaction(session), session)
    recovered = restarted.select_registered(reference["manifest_id"], reference["manifest_digest"])
    lab.check("fresh native bridge recovers exact saved manual manifest",
              recovered["fully_saved"] is True and recovered["receipts"] == saved["receipts"]
              and p05.history_hash() == committed_hash)

    new_bearer, owner = lab.token_for("A")
    assert owner == c.owner
    new_reader = read_client(new_bearer)
    lab.check("new authenticated read client retrieves identical committed progress",
              query_set(new_reader, event) == after)
    # Explicitly selected trusted session: the lab intentionally has many
    # active sessions and must not guess which one the learner meant.
    checkpoint = after[1]["records"][0]
    resumed = route_turn("Tiếp tục học", new_reader, None,
                         context=Context(current=SessionRef(session, checkpoint["skill"]),
                                         assessment=AssessmentMode.CLEAR))
    lab.check("Vietnamese resume routes to exact persisted active checkpoint",
              resumed["status"] == "ACTIVE_CHECKPOINT" and resumed["session_id"] == session
              and resumed["checkpoint"].data["records"] == [checkpoint]
              and p05.history_hash() == committed_hash)
    foreign = read_client(c.foreign)
    lab.check("foreign learner cannot retrieve manual save receipt or checkpoint",
              foreign.first(Query.build("get_event_receipt", {"event_id": event})).data["records"] == []
              and foreign.first(Query.build("get_session_summary", {"session_id": session})).data["records"] == []
              and foreign.first(Query.build("get_item_state", {"entry_keys": [c.catalog.key]})).data["records"][0]["found"] is False
              and p05.history_hash() == committed_hash)

    # F03: use an independent authenticated reader, after accepted save tests.
    print("CONTROL_PHASE mvp_save_recovery", flush=True)
    restored = Recovery(new_reader, OPERATIONS).restore(
        "Tiếp tục học", now=datetime.now(timezone.utc),
        candidate_keys=[c.catalog.key], receipt_ids=[event], session_id=session)
    checks = (
        ("revision", restored.get("revision") == verified["revision"]),
        ("receipt", (restored.get("receipts") or {}).get(event) == verified["receipts"][0]),
        ("save_state", restored.get("save_state") == "REFERENCED_RECEIPTS_PRESENT"),
        ("item", (restored.get("item_states") or {}).get(c.catalog.key, {}).get("classification") == "PREVIOUSLY_STUDIED"),
        ("checkpoint", (restored.get("checkpoint") or {}).get("session_id") == session),
        ("next_action", restored.get("next_action") == "CONTINUE_ACTIVE_CHECKPOINT"),
        ("read_only", restored.get("write_performed") is False and p05.history_hash() == committed_hash),
    )
    for label, passed in checks:
        if not passed:
            print("MVP_RECOVERY_CHECK " + label, flush=True)
        lab.check("MVP integration recovery: " + label, passed)


def qualify_first_save():
    # Start before ChallengeContext creates its usual introduction.
    from p06_4_consent import setup, enroll, RESOURCE, CLIENT, OPENING, literal, request
    from p06_3_evidence import call
    from evidence import Catalog, PIN, ROOT
    from corpus import Corpus
    from submission import Submission, DurableIngress
    from planning import HOSTED_LIFECYCLE

    # Candidate SQL is applied only to this disposable CI database.
    # postgres is the restricted fixture operator, not the owner of every
    # function. Apply candidate DDL using the existing disposable lab admin,
    # never the runtime or hosted database. Publish fixed diagnostic labels only.
    print("CONTROL_PHASE lifecycle_patch", flush=True)
    command = list(lab.psql)
    command[command.index("-U") + 1] = "supabase_admin"
    result = subprocess.run(command, input=Path(
        "pilot/chatgpt-issuer/r04-lifecycle-policy-candidate.sql").read_text(),
        text=True, capture_output=True, timeout=30, check=False)
    if result.returncode:
        errors = ("R04_LIFECYCLE_FUNCTION_MISSING", "R04_LIFECYCLE_ANCHOR_MISMATCH",
                  "R04_LIFECYCLE_METADATA_CHANGED")
        label = next((e for e in errors if e in result.stderr), None)
        if label is None:
            label = ("LIFECYCLE_DDL_OWNERSHIP" if "must be owner" in result.stderr
                     or "permission denied" in result.stderr else "LIFECYCLE_DDL_FAILED")
        print("LIFECYCLE_DIAGNOSTIC " + label, flush=True)
        raise RuntimeError("Lifecycle candidate application failed")
    print("CONTROL_PHASE lifecycle_resolver", flush=True)
    assert lab.sql("select ielts_p03_private.resolve_reducer('session-lifecycle-v1',1::smallint)") == 'session-lifecycle-project-v1'
    print("CONTROL_PHASE lifecycle_direct_deny", flush=True)
    foreign, foreign_owner = lab.token_for('B')
    bad = lab.batch(lab.lifecycle('OPENED',0,0,OPENING,session=uid(),zone=lab.zone_b)
                    | {'policy_version':HOSTED_LIFECYCLE})
    lab.approve(foreign_owner,bad)
    lab.submit(bad,foreign,'REJECTED','POLICY_BLOCKED')
    lab.check('new lifecycle policy rejects direct P03 write',lab.state(foreign_owner)=='0:0:0')

    print("CONTROL_PHASE lifecycle_first_save", flush=True)
    bearer, owner = lab.token_for("A")
    installation, session = uid(), uid()
    catalog = Catalog()
    assert int(lab.state(owner).split(":")[0]) == 0
    setup(owner, installation, (session,))
    enroll(owner, installation)
    source = literal(catalog.source | {"learner_id": owner, "source_ref_id": uid()})
    lab.sql("insert into learner_private.source_refs select "
            f"(jsonb_populate_record(null::learner_private.source_refs,{source})).*;")
    # Exercise the exact pilot guard in the disposable lab, substituting only
    # the enrolled fixture UUIDs. No hosted credentials or production mutation.
    from consent import scope_for
    hosted_resource = "urn:ielts:r04:hosted-pilot"
    hosted_client = "r04-native-qualification-v1"
    gate = Path("pilot/chatgpt-issuer/r04-session-boundary-candidate.sql").read_text()
    for old, new in (("6855d7d4-12b0-49db-a09c-f3f6b35a2d3d", owner),
                     ("35a55b55-ab3e-4e32-a375-843ea602bdae", installation),
                     ("c1ced769-165e-49c4-89fd-3390ef970153", session)):
        assert gate.count(old) == 1
        gate = gate.replace(old, new)
    print("CONTROL_PHASE session_boundary_patch", flush=True)
    result = subprocess.run(command, input=gate, text=True, capture_output=True, timeout=30, check=False)
    if result.returncode:
        raise RuntimeError("R04_SESSION_BOUNDARY_PATCH_FAILED")
    lab.sql(f"update ielts_p064_private.enrollments set resource='{hosted_resource}',client='{hosted_client}' "
            f"where learner_id='{owner}' and installation_id='{installation}'")
    hosted_scope = scope_for(installation, hosted_resource, hosted_client, bearer)
    snap = {"session_id":session}
    bad_session = uid()
    bad_install = hosted_scope | {"installation_id":uid()}
    lab.check("hosted P064 exact enrolled snapshot allowed",
              request(hosted_scope,"snapshot",snap)["status"] == "OK")
    for label, scope, body in (
        ("session",hosted_scope,{"session_id":bad_session}),
        ("missing session",hosted_scope,{}),
        ("installation",bad_install,snap),
        ("client",hosted_scope | {"client":"wrong"},snap),
    ):
        lab.check("hosted P064 denies wrong " + label, request(scope,"snapshot",body) == {"status":"DENIED"})
    lab.check("hosted P065 correct session denied before durable owner gate",
              execute(hosted_scope,"snapshot",snap) == {"status":"DENIED"})
    lab.sql(f"insert into ielts_p065_private.lab_owners values ('{owner}','{installation}')")
    lab.check("hosted P065 exact enrolled snapshot allowed in disposable activated fixture",
              execute(hosted_scope,"snapshot",snap)["status"] == "OK")
    for label, scope, body in (
        ("session",hosted_scope,{"session_id":bad_session}),
        ("missing session",hosted_scope,{}),
        ("installation",bad_install,snap),
        ("client",hosted_scope | {"client":"wrong"},snap),
    ):
        lab.check("hosted P065 denies wrong " + label, execute(scope,"snapshot",body) == {"status":"DENIED"})
    lab.check("hosted direct consent issue remains denied before trusted approval",
              request(hosted_scope,"issue",snap) == {"status":"DENIED"})
    for op in ("authorize","register","execute","reconcile","activity","observe"):
        lab.check("hosted P065 blocks " + op + " pending trusted approval",
                  execute(hosted_scope,op,snap) == {"status":"DENIED"})
    lab.check("hosted denied operations create no grant or event",
              lab.state(owner) == "0:0:0" and lab.sql("select count(*) from ielts_p064_private.grants") == "0")
    # Approval authority is qualified while the hosted snapshot-only gate
    # remains closed. Disposable operator creates fixture records, never runtime.
    print("CONTROL_PHASE trusted_approval_candidate", flush=True)
    result = subprocess.run(command, input=Path(
        "pilot/chatgpt-issuer/r04-trusted-approval-candidate.sql").read_text(),
        text=True, capture_output=True, timeout=30, check=False)
    if result.returncode:
        raise RuntimeError("R04_TRUSTED_APPROVAL_CANDIDATE_FAILED")
    lab.check("approval table forced RLS and no direct runtime access",
              lab.sql("select relrowsecurity and relforcerowsecurity from pg_class where oid='ielts_r04_approval.approvals'::regclass") == "t"
              and lab.sql("select not exists(select from (values ('anon'),('authenticated'),('service_role'),('ielts_p064_save'),('ielts_p065_executor'),('ielts_p064_authority')) r(name) where has_table_privilege(name,'ielts_r04_approval.approvals','SELECT,INSERT,UPDATE,DELETE'))") == "t")
    lab.check("only designated internal roles can call approval helpers",
              lab.sql("select has_function_privilege('ielts_p065_executor','ielts_r04_approval.claim_v1(jsonb,jsonb,bigint)','EXECUTE') and has_function_privilege('ielts_p064_authority','ielts_r04_approval.claimed_v1(jsonb,jsonb,bigint)','EXECUTE') and not has_function_privilege('ielts_p064_authority','ielts_r04_approval.claim_v1(jsonb,jsonb,bigint)','EXECUTE') and not has_function_privilege('ielts_p064_save','ielts_r04_approval.claim_v1(jsonb,jsonb,bigint)','EXECUTE') and not has_function_privilege('ielts_p064_save','ielts_r04_approval.claimed_v1(jsonb,jsonb,bigint)','EXECUTE')") == "t")
    # Read-only catalog assertions in the existing disposable fixture.
    # These do not qualify the hosted owner-controlled deployment transaction.
    lab.check("approval schema and table have designated operator ownership",
              lab.sql("select n.nspowner='postgres'::regrole and c.relowner='postgres'::regrole "
                      "from pg_namespace n join pg_class c on c.relnamespace=n.oid "
                      "where n.nspname='ielts_r04_approval' and c.relname='approvals'") == "t")
    lab.check("approval table has exactly the designated operator policy",
              lab.sql("select count(*)=1 and coalesce(bool_and(policyname='operator_only' "
                      "and roles=ARRAY['postgres']::name[] and cmd='ALL' and qual='true' and with_check='true'),false) "
                      "from pg_policies where schemaname='ielts_r04_approval' and tablename='approvals'") == "t")
    lab.check("approval schema table and helpers have no PUBLIC ACL entries",
              lab.sql("select not exists(select from pg_namespace n, "
                      "lateral aclexplode(coalesce(n.nspacl,acldefault('n',n.nspowner))) a "
                      "where n.nspname='ielts_r04_approval' and a.grantee=0) "
                      "and not exists(select from pg_class c, "
                      "lateral aclexplode(coalesce(c.relacl,acldefault('r',c.relowner))) a "
                      "where c.oid='ielts_r04_approval.approvals'::regclass and a.grantee=0) "
                      "and not exists(select from pg_proc p join pg_namespace n on n.oid=p.pronamespace, "
                      "lateral aclexplode(coalesce(p.proacl,acldefault('f',p.proowner))) a "
                      "where n.nspname='ielts_r04_approval' and a.grantee=0)") == "t")
    lab.check("approval helper ownership security mode and fixed search path",
              lab.sql("select count(*)=2 and coalesce(bool_and(p.proowner='postgres'::regrole "
                      "and p.prosecdef and p.provolatile='v' and "
                      "p.proconfig=ARRAY['search_path=pg_catalog, pg_temp']),false) "
                      "from pg_proc p join pg_namespace n on n.oid=p.pronamespace "
                      "where n.nspname='ielts_r04_approval'") == "t")
    lab.check("approval runtime and client roles have no table privileges",
              lab.sql("select not exists(select from (values ('anon'),('authenticated'),('service_role'),"
                      "('ielts_p063_ingress'),('ielts_p064_save'),('ielts_p064_settings'),"
                      "('ielts_p064_authority'),('ielts_p065_executor')) r(name) "
                      "where has_table_privilege(name,'ielts_r04_approval.approvals',"
                      "'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER'))") == "t")
    lab.check("approval helpers are not executable by client or ingress roles",
              lab.sql("select not exists(select from (values ('anon'),('authenticated'),('service_role'),"
                      "('ielts_p063_ingress'),('ielts_p064_save'),('ielts_p064_settings')) r(name) "
                      "cross join pg_proc p join pg_namespace n on n.oid=p.pronamespace "
                      "where n.nspname='ielts_r04_approval' and has_function_privilege(name,p.oid,'EXECUTE'))") == "t")
    from uuid import UUID, uuid5
    approval_id, action_id = uid(), uid()
    proposal_digest = "a"*64
    grant_id = str(uuid5(UUID(approval_id), "p06-4-grant-v1:"+proposal_digest))
    approved_body = {"session_id":session,"grant_id":grant_id,
        "action":{"id":action_id}, "confirmation":{"id":approval_id,"decision":"approved","proposal_digest":proposal_digest},
        "manifest":{"mode":"manual","consent_basis":"explicit","initial_owner_revision":0,
            "action_id":action_id,"owner_id":owner,"installation_id":installation,"session_id":session,"resource":hosted_resource},
        "expected_activity_revision":0,"expected_activity_digest":"b"*64}
    # These are authority-binding fixtures, not valid P064 learning manifests.
    # Only test the claim primitives; the actual writer gate stays closed.
    def claim(scope=hosted_scope, body=approved_body, revision=0):
        return f"ielts_r04_approval.claim_v1({literal(scope)},{literal(body)},{revision})"
    nested_body = {k:v for k,v in approved_body.items() if k not in ("expected_activity_revision","expected_activity_digest")}
    def claimed(scope=hosted_scope, body=nested_body, revision=0):
        return f"ielts_r04_approval.claimed_v1({literal(scope)},{literal(body)},{revision})"
    lab.check("missing independent approval cannot be claimed",lab.sql("select "+claim())=="f")
    prefix = ("insert into ielts_r04_approval.approvals(approval_id,grant_id,scope,request_body,approved_revision,approved_at,expires_at) values ("
              + f"'{approval_id}','{grant_id}',{literal(hosted_scope)},{literal(approved_body)},0,")
    lab.sql(prefix+"clock_timestamp()-interval '2 minutes',clock_timestamp()-interval '1 minute')")
    lab.check("expired approval denied",lab.sql("select "+claim())=="f")
    lab.sql(f"delete from ielts_r04_approval.approvals where approval_id='{approval_id}'")
    lab.sql(prefix+"clock_timestamp(),clock_timestamp()+interval '2 minutes')")
    # The unconsumed row is a binding fixture, not a full learning manifest.
    lab.check("unconsumed approval fixture does not open snapshot-only gate",
              execute(hosted_scope,"authorize",approved_body)=={"status":"DENIED"}
              and request(hosted_scope,"issue",nested_body)=={"status":"DENIED"}
              and lab.sql(f"select consumed_xid is null from ielts_r04_approval.approvals where approval_id='{approval_id}'")=="t"
              and lab.sql("select count(*) from ielts_p064_private.grants")=="0"
              and lab.sql("select count(*) from ielts_p065_private.manifests")=="0"
              and lab.state(owner)=="0:0:0")
    lab.check("wrong revision denied",lab.sql("select "+claim(revision=1))=="f")
    for label, changed in (("owner",{"owner_id":uid()}),("installation",{"installation_id":uid()}),
                           ("Auth session",{"auth_session_id":uid()}),("client",{"client":"wrong"})):
        lab.check("approval rejects substituted "+label,lab.sql("select "+claim(scope=hosted_scope|changed))=="f")
    lab.check("approval rejects substituted session",lab.sql("select "+claim(body=approved_body|{"session_id":uid()}))=="f")
    lab.check("approval rejects substituted digest",lab.sql("select "+claim(body=approved_body|{"confirmation":approved_body["confirmation"]|{"proposal_digest":"c"*64}}))=="f")
    lab.check("approval rejects substituted manifest",lab.sql("select "+claim(body=approved_body|{"manifest":approved_body["manifest"]|{"mode":"auto"}}))=="f")
    lab.check("claim not visible before consumption",lab.sql("select "+claimed())=="f")
    # Separate statements in the SAME transaction, followed by rollback.
    trial=lab.sql("begin; select "+claim()+"; select "+claimed()+"; select "+claim()+"; rollback;")
    lab.check("one atomic claim, nested same-transaction proof and rollback",trial.splitlines()==["t","t","f"])
    lab.check("rollback restores unused approval",lab.sql(f"select consumed_xid is null from ielts_r04_approval.approvals where approval_id='{approval_id}'")=="t")
    trial=lab.sql("begin; select "+claim()+"; select "+claimed()+"; commit;")
    lab.check("exact approval claim commits once",trial.splitlines()==["t","t"])
    lab.check("committed approval cannot be reused or claimed in another transaction",
              lab.sql("select "+claim()+"; select "+claimed()+";").splitlines()==["f","f"])
    lab.check("approval does not bypass still-closed writer",
              execute(hosted_scope,"authorize",approved_body)=={"status":"DENIED"}
              and request(hosted_scope,"issue",nested_body)=={"status":"DENIED"}
              and lab.state(owner)=="0:0:0")
    # Keep this disposable test fixture out of the legacy replay inventory.
    lab.sql(f"delete from ielts_r04_approval.approvals where approval_id='{approval_id}'")
    # Release the already-tested approval gate ONLY in the disposable lab.
    # Cloud snapshot-only candidate is not changed.
    print("CONTROL_PHASE trusted_consent_e2e", flush=True)
    result = subprocess.run(command, input=Path(
        "pilot/chatgpt-issuer/r04-trusted-consent-e2e-lab.sql").read_text(),
        text=True, capture_output=True, timeout=30, check=False)
    if result.returncode:
        raise RuntimeError("R04_TRUSTED_CONSENT_E2E_RELEASE_FAILED")
    sys.path.insert(0, str(Path("pilot/chatgpt-issuer").resolve()))
    from operator_approval import review as operator_review, prepare as operator_prepare
    from native_first_save import exact_first_manifest
    from planning import digest as manifest_digest
    reviewed = {}
    approval_rows = []
    interrupted = {}

    def stored(scope, body, revision):
        # Only this independent disposable operator fixture writes approvals.
        assert scope == hosted_scope and revision == 0
        assert body["manifest"] == reviewed["manifest"]
        assert body["confirmation"]["proposal_digest"] == reviewed["proposal_digest"]
        confirmation = body["confirmation"]["id"]
        grant = body["grant_id"]
        lab.sql("insert into ielts_r04_approval.approvals "
                "(approval_id,grant_id,scope,request_body,approved_revision,expires_at) values ("
                + f"'{confirmation}','{grant}',{literal(scope)},{literal(body)},{revision},clock_timestamp()+interval '2 minutes')")
        approval_rows.append(confirmation)

    def consent_e2e(scope, operation, body):
        try:
            return consent_e2e_checked(scope, operation, body)
        except Exception:
            # Fixed source coordinates only; never log request values or exception text.
            import traceback
            for frame in traceback.extract_tb(sys.exc_info()[2]):
                if Path(frame.filename).name == '_ci_p066_native.py':
                    print(f'CONSENT_TEST_LINE _ci_p066_native.py:{frame.lineno}', flush=True)
            raise

    def consent_e2e_checked(scope, operation, body):
        if operation != "authorize":
            return execute(scope,operation,body)
        print("CONTROL_PHASE consent_forged_check", flush=True)
        assert scope == hosted_scope and body["manifest"] == reviewed["manifest"]
        assert manifest_digest(body["manifest"]) == reviewed["proposal_digest"]
        assert lab.state(owner) == "0:0:0"
        # Same fully valid request from runtime, no independently approved row.
        lab.check("valid but forged confirmation cannot authorize",
                  execute(scope,operation,body)=={"status":"DENIED"}
                  and lab.sql("select count(*) from ielts_p064_private.grants")=="0")
        print("CONTROL_PHASE consent_operator_review", flush=True)
        operator_out = io.StringIO()
        class OperatorDecision:
            def __init__(self, approve):
                self.approve = approve
            def readline(self, size):
                assert size == 80
                rendered = operator_out.getvalue()
                envelope = json.loads(rendered.split("\nRequest digest: ",1)[0])
                assert envelope == {"scope":scope,"body":body}
                _, request_digest, revision = operator_prepare(scope,body)
                assert revision == 0 and body["manifest"] == reviewed["manifest"]
                return "APPROVE "+request_digest+"\n" if self.approve else "DECLINE\n"
        # Two separate operator interactions; no approval on decline.
        lab.check("independent operator decline stores no approval",
                  operator_review(scope,body,OperatorDecision(False),operator_out,stored) is False
                  and not approval_rows)
        operator_out = io.StringIO()
        lab.check("independent exact full-request review stores one approval",
                  operator_review(scope,body,OperatorDecision(True),operator_out,stored) is True
                  and len(approval_rows)==1)
        print("CONTROL_PHASE consent_direct_and_tamper", flush=True)
        nested = {k:v for k,v in body.items() if k not in ("expected_activity_revision","expected_activity_digest")}
        lab.check("direct P064 issue cannot consume an independent approval",
                  request(scope,"issue",nested)=={"status":"DENIED"})
        tampered = body | {"manifest":body["manifest"] | {"mode":"auto"}}
        lab.check("substituted manifest rejected before grant registration",
                  execute(scope,operation,tampered)=={"status":"DENIED"}
                  and lab.sql("select count(*) from ielts_p064_private.grants")=="0")
        # Force registration failure AFTER claim/issue; verify transaction
        # rollback on a fully valid approval/manifest (not just helper rollback).
        print("CONTROL_PHASE consent_registration_fault", flush=True)
        lab.sql("""create function ielts_p065_private.r04_registration_fault() returns trigger language plpgsql as $fault$
          begin raise exception 'synthetic registration fault' using errcode='23514'; end; $fault$;
          create trigger r04_registration_fault before insert on ielts_p065_private.manifests
          for each row execute function ielts_p065_private.r04_registration_fault();""")
        try:
            failed = execute(scope,operation,body)
            lab.check("registration failure rolls back claim and grant",
                      failed.get("status") != "REGISTERED"
                      and lab.sql("select count(*) from ielts_p064_private.grants")=="0"
                      and lab.sql("select count(*) from ielts_p065_private.manifests")=="0"
                      and lab.sql(f"select consumed_xid is null from ielts_r04_approval.approvals where approval_id='{approval_rows[0]}'")=="t"
                      and lab.state(owner)=="0:0:0")
        finally:
            lab.sql("drop trigger r04_registration_fault on ielts_p065_private.manifests;"
                    "drop function ielts_p065_private.r04_registration_fault();")
        print("CONTROL_PHASE a07_interruption_before_registration", flush=True)
        interrupted.update(scope=scope, body=body)
        return {"status": "PENDING"}
    for _ in range(40):
        try:
            if p05.direct(bearer, p05.document("get_my_profile"))[0] == 200:
                break
        except OSError:
            pass
        time.sleep(.25)
    else:
        raise RuntimeError("P05 lab unavailable")

    def read_call(operation, args):
        code, data = p05.direct(bearer, contract.request_for(operation,args))
        if code != 200:
            raise ValueError("read unavailable")
        return data

    def build_native(resource, client, transport):
        sub = Submission(installation, resource, client, bearer, transport)
        return NativeBridge(DurableIngress(installation, session, bearer, lambda *args: call("A",*args),
            catalog, Reader(read_call), Corpus(ROOT,PIN,private_projection=True), resource=resource,
            client=client, request=request, opening_checkpoint=OPENING, submission=sub,
            lifecycle_policy=HOSTED_LIFECYCLE), session)
    native = build_native(hosted_resource, hosted_client, consent_e2e)
    out = io.StringIO()

    class ScriptedFirst:
        def readline(self, size):
            if size == 16:
                assert catalog.expression in out.getvalue()
                return "SEEN\n"
            assert size == 80
            preview = json.loads(out.getvalue().split("\nType SEEN to acknowledge this synthetic introduction, or DECLINE.\n",1)[1].rsplit("\nType ",1)[0])
            assert preview["manifest"]["initial_owner_revision"] == 0
            assert int(lab.state(owner).split(":")[0]) == 0
            reviewed.update(preview)
            return "APPROVE " + preview["proposal_digest"] + "\n"

    print("CONTROL_PHASE consent_first_save", flush=True)
    result = first_save(native, Reader(read_call), ScriptedFirst(), out,
                        catalog=catalog, owner=owner, installation=installation,
                        resource=hosted_resource, session=session, lifecycle_policy=HOSTED_LIFECYCLE)
    assert result["status"] == "PENDING"
    del native
    old = approval_rows[0]
    lab.sql(f"update ielts_r04_approval.approvals set approved_at=clock_timestamp()-interval '4 minutes',"
            f"expires_at=clock_timestamp()-interval '2 minutes' where approval_id='{old}'")
    archive = f"select md5(a::text) from ielts_r04_approval.approvals a where approval_id='{old}';"
    evidence = "select md5(a::text) from ielts_p063_private.attestations a;"
    before = lab.sql(archive + evidence)
    lab.check("interrupted A07 retains exact pending introduction and accounted presentation",
              lab.sql("select string_agg(state,',' order by kind) from ielts_p065_private.session_activities")
              == "VALIDATED,ACCOUNTED" and lab.state(owner) == "0:0:0")
    assert execute(hosted_scope, "authorize", interrupted["body"]) == {"status": "DENIED"}
    patch = Path("pilot/chatgpt-issuer/r04-hosted-first-save-recovery.sql").read_text()
    # The disposable guards above retain the fixture's Auth check and UUIDs.
    for schema, hosted_hash in (("p064", "9060b4b1b1039f1225607c88aa6d4f2e"),
                                ("p065", "1181b7aea53e5528c6d5a5b6a4d83980")):
        local_hash = lab.sql(f"select md5(prosrc) from pg_proc where oid="
                             f"'ielts_{schema}_private.request_v1(jsonb,text,jsonb)'::regprocedure")
        patch = patch.replace(hosted_hash, local_hash)
    lab.sql("create role ielts_r04_operator; create role ielts_r04_ingress; create role ielts_r04_save;")
    patch = ("GRANT ielts_p064_authority TO postgres WITH ADMIN TRUE, INHERIT FALSE, SET FALSE;\n"
             "SET SESSION AUTHORIZATION postgres;\n" + patch)
    rehearsal = subprocess.run(command, input=patch, text=True, capture_output=True, check=True, timeout=30)
    assert "R04_HOSTED_FIRST_SAVE_RECOVERY_CHECKED" in rehearsal.stdout
    subprocess.run(command, input=patch.replace("ROLLBACK;", "COMMIT;"), text=True,
                   capture_output=True, check=True, timeout=30)
    bearer, same_owner = lab.token_for("A")
    assert same_owner == owner
    current = scope_for(installation, hosted_resource, hosted_client, bearer)
    assert current["auth_session_id"] != hosted_scope["auth_session_id"]
    recovered = {}

    def recovery_request(scope, operation, body):
        from uuid import UUID, uuid5

        if operation != "authorize":
            return execute(scope, operation, body)
        assert scope == current and body["opening"]["recovery_approval_id"] == old
        assert body["manifest"]["required_event_ids"] == interrupted["body"]["manifest"]["required_event_ids"]
        assert execute(scope, operation, body) == {"status": "DENIED"}
        direct = request(scope, "issue", body)
        assert direct == {"status": "REJECTED", "code": "EVIDENCE_MISMATCH"}, direct
        digest = operator_prepare(scope, body)[1]

        def store(approved_scope, approved_body, revision):
            lab.sql("insert into ielts_r04_approval.approvals "
                    "(approval_id,grant_id,scope,request_body,approved_revision,expires_at) values ("
                    f"'{approved_body['confirmation']['id']}','{approved_body['grant_id']}',"
                    f"{literal(approved_scope)},{literal(approved_body)},{revision},clock_timestamp()+interval '2 minutes')")

        assert operator_review(scope, body, io.StringIO("APPROVE " + digest + "\n"), io.StringIO(), store)
        tampered = body | {"opening": body["opening"] | {"recovery_approval_id": uid()}}
        assert execute(scope, operation, tampered) == {"status": "DENIED"}
        bad_confirmation = uid()
        bad_grant = str(uuid5(UUID(bad_confirmation),
                              "p06-4-grant-v1:" + body["confirmation"]["proposal_digest"]))
        tampered |= {"grant_id": bad_grant, "confirmation": body["confirmation"] | {"id": bad_confirmation}}
        store(scope, tampered, 0)
        assert execute(scope, operation, tampered) == {"status": "DENIED"}
        assert lab.sql(f"select consumed_xid is null from ielts_r04_approval.approvals "
                       f"where approval_id='{bad_confirmation}'") == "t"
        result = execute(scope, operation, body)
        assert result.get("status") == "REGISTERED", result
        assert execute(scope, operation, body).get("status") == "REGISTERED"
        recovered.update(body=body)
        return result

    durable = Submission(installation, hosted_resource, hosted_client, bearer, recovery_request)
    original = operator_prepare(interrupted["scope"], interrupted["body"])[0]
    original = (original["scope"], original["body"], 0)
    out = io.StringIO()
    assert recover_first_save(durable, Reader(read_call), ScriptedLearner(out, False, "manual"), out,
                              original=original, current=current, catalog=catalog)["status"] == "REJECTED"
    assert not recovered
    out = io.StringIO()
    result = recover_first_save(durable, Reader(read_call), ScriptedLearner(out, True, "manual"), out,
                                original=original, current=current, catalog=catalog)
    lab.check("cross-session A07 recovery saves only after fresh learner and independent operator review",
              result["status"] == "FIRST_SAVE_VERIFIED" and result["revision"] == 2
              and int(lab.state(owner).split(":")[0]) == 2
              and lab.sql(archive + evidence) == before
              and lab.sql("select count(*) from ielts_p064_private.grants") == "1"
              and lab.sql("select count(*) from ielts_p065_private.manifests") == "1")
    assert durable.resume(result["reference"])["fully_saved"] is True
    native = build_native(hosted_resource, hosted_client, recovery_request)
    lab.check("first-save path refuses non-fresh learner before another capture",
              first_save(native, Reader(read_call), ScriptedFirst(), out, catalog=catalog, owner=owner,
                         installation=installation, resource=hosted_resource, session=session, lifecycle_policy=HOSTED_LIFECYCLE)["code"] == "NOT_FRESH_LEARNER")
    lab.check("opening uses hosted lifecycle policy and introduction retains SRS policy",
              lab.sql(f"select string_agg(policy_version,',' order by commit_sequence) from learner_private.learning_events where learner_id='{owner}'")
              == HOSTED_LIFECYCLE + ",learning-policy-v1")
    lab.check("trusted consent end-to-end verified both exact P05 receipts",
              result.get("status")=="FIRST_SAVE_VERIFIED"
              and lab.sql(f"select count(*) from learner_private.learning_events where learner_id='{owner}'")== "2")
    qualify_cloud_continuation(lab, build_native, execute, Reader(read_call), current, catalog,
                               owner, installation, session, result["event_ids"][1], bearer, command)
    # Transition tests are existing local policy tests, not permission to
    # approve pause/close with the pilot's manual-only authority.
    lab.sql(f"update ielts_p064_private.enrollments set resource='{RESOURCE}',client='{CLIENT}' "
            f"where learner_id='{owner}' and installation_id='{installation}'")
    native = build_native(RESOURCE, CLIENT, execute)
    assert native.action(uid(),"open").get("status")=="OBSERVED"
    print("CONTROL_PHASE lifecycle_transitions", flush=True)
    for message, mode, state, kind in (("Pause the session and save progress","pause_save","paused","SESSION_PAUSED"),
                                       ("Kết thúc buổi học","session_end","closed","SESSION_CLOSED")):
        act = uid()
        native.action(act,"message",text=message)
        writer = io.StringIO()
        grant = review_save(native,act,ScriptedLearner(writer,True,mode),writer)
        assert grant["status"] == "REGISTERED"
        report = json.loads(writer.getvalue().rsplit("\nType ",1)[0])
        event = report["manifest"]["batches"][-1]["document"]["events"][-1]
        assert event["policy_version"] == HOSTED_LIFECYCLE and event["event_type"] == kind
        result = native.resume_registered()
        lab.check("new lifecycle transition " + kind, result["fully_saved"] is True
                  and result["checkpoint"]["status"] == state
                  and lab.sql(f"select policy_version from learner_private.learning_events where event_id='{event['event_id']}'") == HOSTED_LIFECYCLE)



def qualify_cloud_continuation(lab, build_native, execute, reader, scope, catalog,
                               owner, installation, session, introduction, bearer, command):
    from bridge import NativeBridge
    from native_continuation import checked_request, finish_continuation, prepare_continuation
    from operator_approval import prepare as operator_prepare, review as operator_review
    from submission import Submission

    native = build_native(scope["resource"], scope["client"], execute)
    request = prepare_continuation(native, reader, io.StringIO("SEEN\n"), io.StringIO(),
                                   catalog=catalog, session=session, introduction=introduction,
                                   export_request=native._ingress.independent_review_request)
    assert isinstance(request, tuple), request
    document = checked_request(*request, catalog=catalog, owner=owner,
                               installation=installation, session=session)
    body = document["body"]
    _, request_digest, revision = operator_prepare(scope, body)
    assert revision == 2
    event = body["manifest"]["required_event_ids"][0]
    assert event != introduction
    assert execute(scope, "authorize", body) == {"status": "DENIED"}
    assert lab.state(owner).split(":")[0] == "2"
    policy = Path("pilot/chatgpt-issuer/r04-hosted-continuation-policy.sql").read_text()
    policy = policy[policy.index("CREATE POLICY"):policy.index("SELECT 'DSE_CONTINUATION")]
    policy = policy.replace("6855d7d4-12b0-49db-a09c-f3f6b35a2d3d",owner).replace(
        "35a55b55-ab3e-4e32-a375-843ea602bdae",installation).replace(
        "c1ced769-165e-49c4-89fd-3390ef970153",session).replace(
        "a6f0035e-70f0-5d62-82aa-ed92d1e02e83",introduction)
    lab.sql(policy)
    lab.sql("grant usage on schema ielts_r04_approval to ielts_r04_operator; "
            "grant insert (approval_id,grant_id,scope,request_body,approved_revision,expires_at) "
            "on ielts_r04_approval.approvals to ielts_r04_operator")
    from p06_4_consent import literal

    def store(s, b, rev):
        sql = ("SET SESSION AUTHORIZATION ielts_r04_operator; "
               "insert into ielts_r04_approval.approvals "
               "(approval_id,grant_id,scope,request_body,approved_revision,expires_at) values ("
               f"'{b['confirmation']['id']}','{b['grant_id']}',{literal(s)},{literal(b)},{rev},"
               "clock_timestamp()+interval '2 minutes') returning true;")
        result = subprocess.run(command, input=sql, capture_output=True, text=True, timeout=30)
        if result.returncode:
            error = result.stderr.lower()
            label = ("RLS" if "row-level security" in error else "PRIVILEGE" if "permission denied" in error
                     else "CONSTRAINT" if "constraint" in error else "OTHER")
            print("CONTROL_PHASE continuation_operator_" + label, flush=True)
            raise RuntimeError("CONTINUATION_OPERATOR_INSERT_REJECTED")
    assert not operator_review(scope, body, io.StringIO("DECLINE\n"), io.StringIO(), store)
    assert execute(scope, "authorize", body) == {"status": "DENIED"}
    assert lab.state(owner).split(":")[0] == "2"
    assert operator_review(scope, body, io.StringIO("APPROVE "+request_digest+"\n"), io.StringIO(), store)
    tampered = body | {"expected_activity_digest": "0"*64}
    assert execute(scope, "authorize", tampered).get("status") != "REGISTERED"
    assert lab.state(owner).split(":")[0] == "2"
    def interrupted(s, op, payload):
        result = execute(s, op, payload)
        if op == "execute" and result.get("status") == "COMMITTED":
            raise OSError("simulated lost response")
        return result
    native = build_native(scope["resource"], scope["client"], interrupted)
    sub = Submission(installation, scope["resource"], scope["client"], bearer, interrupted)
    saved = finish_continuation(native, reader, sub, document, current_scope=scope, execute=True)
    assert saved["status"] == "SAVE_VERIFIED", saved
    assert saved["revision"] == 3 and saved["receipts"][0]["event_id"] == event
    assert saved["receipts"][0]["committed_revision"] == 3
    fresh = build_native(scope["resource"], scope["client"], execute)
    assert isinstance(fresh, NativeBridge)
    repeat = finish_continuation(fresh, reader, sub, document, current_scope=scope, execute=True)
    lab.check("revision two continuation survives lost execution response with exact P05 receipt and no duplicate",
              repeat == saved and lab.state(owner).split(":")[0] == "3")
    lab.check("continuation preserves existing opening and introduction",
              lab.sql(f"select string_agg(event_type::text,',' order by commit_sequence) "
                      f"from learner_private.learning_events where learner_id='{owner}'")
              == "SESSION_OPENED,ITEM_INTRODUCED,ITEM_REENCOUNTERED")

    from uuid import UUID, uuid5
    confirmation = uid()
    activity = execute(scope, "snapshot", {"session_id": session})
    stale = body | {
        "confirmation": body["confirmation"] | {"id": confirmation},
        "grant_id": str(uuid5(UUID(confirmation), "p06-4-grant-v1:" + body["confirmation"]["proposal_digest"])),
        "expected_activity_revision": activity["activity_revision"],
        "expected_activity_digest": activity["activity_digest"],
    }
    store(scope, stale, revision)
    lab.check("revision 3 rejects a separately approved stale revision 2 manifest before consumption",
              execute(scope, "authorize", stale) == {"status": "DENIED"}
              and lab.sql(f"select consumed_xid is null from ielts_r04_approval.approvals "
                          f"where approval_id='{confirmation}'") == "t"
              and lab.state(owner).split(":")[0] == "3")


def qualify_error_observation():
    """Real disposable error-only exercise, explicit group, manual save, P05 readback."""
    import subprocess
    command = list(lab.psql)
    command[command.index("-U") + 1] = "supabase_admin"
    result = subprocess.run(command, input=Path("supabase/p06-5/error-observation.sql").read_text(),
                            text=True, capture_output=True, timeout=30, check=False)
    if result.returncode:
        label = next((s for s in ("DISPOSABLE_LAB_REQUIRED", "ERROR_EVENT_FUNCTION_MISSING",
                                  "ERROR_EVENT_ANCHOR_MISMATCH", "ERROR_EVENT_METADATA_CHANGED")
                      if s in result.stderr), "ERROR_EVENT_SQL_FAILED")
        print("ERROR_EVENT_DIAGNOSTIC " + label, flush=True)
        raise RuntimeError(label)
    lab.check("legacy projector retains original column privileges",
              lab.sql("select has_column_privilege('ielts_p03_writer','learner_private.error_groups','last_seen','UPDATE') "
                      "and has_column_privilege('ielts_p03_writer','learner_private.error_groups','next_action','UPDATE') "
                      "and not has_column_privilege('ielts_p03_writer','learner_private.error_groups','status','UPDATE')") == "t")
    c = ChallengeContext()
    group = uid()

    def reader_for(bearer):
        def read(operation, args):
            code, data = p05.direct(bearer, contract.request_for(operation, args))
            if code != 200:
                raise ValueError("read unavailable")
            return data
        return Reader(read)

    reader = reader_for(c.bearer)
    events = []
    approved_group = uid()
    approved_events = []
    for index, session in enumerate(c.sessions[:4]):
        approved = index >= 2
        selected_group = approved_group if approved else group
        selected_policy = 'learning-policy-v1' if approved else 'p03-synthetic-v1'
        native = NativeBridge(c.interaction(session), session)
        before = p05.history_hash()
        revision = int(lab.state(c.owner).split(":")[0])
        captured = capture_recall(native, io.StringIO("cramming\n"), io.StringIO(),
                                  catalog=c.catalog, introduction=c.intro_event_id, revision=revision,
                                  **({"error_group": selected_group, "error_category": "word-form"} if approved
                                     else {"synthetic_error_group": selected_group, "synthetic_error_category": "fixture"}))
        lab.check("reviewed mismatch receives error-specific evidence without write " + selected_policy,
                  captured["status"] == "VALIDATED" and captured["attestation"]["scope"] ==
                  "OBJECTIVE_ERROR_OBSERVED" and p05.history_hash() == before)
        event = captured["attestation"]["event_id"]
        (approved_events if approved else events).append(event)
        assert native.action(uid(), "leave", exercise_id=captured["exercise_id"])["status"] == "EXERCISE_LEFT"
        action = uid()
        native.action(action, "message", text="Lưu kết quả buổi học")
        out = io.StringIO()
        refused = register_save(native, session, action, ScriptedLearner(out, False, "manual"), out)
        lab.check("error observation decline leaves learning history unchanged",
                  refused["status"] == "REJECTED" and p05.history_hash() == before)
        out = io.StringIO()
        grant = register_save(native, session, action, ScriptedLearner(out, True, "manual"), out)
        assert grant["status"] == "REGISTERED"
        manifest = grant["reviewed_manifest"]
        lab.check("error proposal is exact and registration has no learning writes",
                  manifest["required_event_ids"] == [event]
                  and manifest["batches"][0]["document"]["events"][0]["event_type"] == "ERROR_OBSERVED"
                  and p05.history_hash() == before)
        saved = resume_save(native, reader, grant["reference"], manifest, execute=True)
        assert saved["status"] == "SAVE_VERIFIED", saved.get("code")
        after = p05.history_hash()
        history = reader.first(Query.build("get_error_history", {"group_id": selected_group, "session_id": session})).data
        receipt = reader.first(Query.build("get_event_receipt", {"event_id": event})).data
        lab.check("persisted error occurrence and receipt agree on exact identity and revision",
                  len(history["records"]) == 1 and history["records"][0]["event_id"] == event
                  and history["records"][0]["error_id"] == event
                  and history["records"][0]["group_id"] == selected_group
                  and history["records"][0]["session_id"] == session
                  and history["records"][0]["verified_cause"] is None
                  and history["records"][0]["policy_version"] == selected_policy
                  and receipt["records"] == saved["receipts"]
                  and receipt["revision"] == revision + 1 and after != before)
        lab.check("error save duplicate retains exact receipt and unchanged history",
                  resume_save(native, reader, grant["reference"], manifest, execute=True) == saved
                  and p05.history_hash() == after)
        lab.check("error occurrence accounts for the original activity",
                  lab.sql(f"select state from ielts_p065_private.session_activities where event_id='{event}'") == "ACCOUNTED")
        if approved:
            lab.check("approved policy retains canonical mismatch and correction without cause",
                      lab.sql(f"select original_answer || ':' || verified_correction || ':' || (verified_cause is null)::text from learner_private.error_occurrences where event_id='{event}'") == "cramming:cram:true")
    approved_history = reader.first(Query.build("get_error_history", {"group_id": approved_group})).data["records"]
    lab.check("approved policy persists separate recurring observations in the explicitly selected group",
              len(approved_history) == 2 and {row["event_id"] for row in approved_history} == set(approved_events))
    history = reader.first(Query.build("get_error_history", {"group_id": group})).data["records"]
    lab.check("two independent error observations retain separate occurrences in explicitly selected group",
              {row["event_id"] for row in history} == set(events) and len(history) == 2)
    foreign = reader_for(c.foreign)
    lab.check("foreign learner cannot retrieve error group occurrences or receipts",
              foreign.first(Query.build("get_error_history", {"group_id": group})).data["records"] == []
              and all(foreign.first(Query.build("get_event_receipt", {"event_id": event})).data["records"] == []
                      for event in events + approved_events)
              and foreign.first(Query.build("get_error_history", {"group_id": approved_group})).data["records"] == [])


if __name__ == "__main__":
    qualify_first_save()
    main()
    qualify_recall()
    qualify_manual_save()
    qualify_save_readback()

    try:
        qualify_error_observation()
    except Exception:
        # Existing bounded CI diagnostic: location only, no payload or credentials.
        import traceback
        for frame in traceback.extract_tb(sys.exc_info()[2]):
            if Path(frame.filename).name == "_ci_p066_native.py":
                print(f"CONSENT_TEST_LINE _ci_p066_native.py:{frame.lineno}", flush=True)
        raise
