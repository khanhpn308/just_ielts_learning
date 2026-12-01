"""P06.6C.3 private local review and receipt lifecycle in synthetic lab."""
import io
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path("tutor/p06-6").resolve()))
from bridge import NativeBridge
from native_console import review_save
from native_capture import capture_encounter
from native_recall import capture_recall
from native_first_save import first_save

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
    granted = review_save(bridge, action, ScriptedLearner(writer, True, "manual"), writer)
    assert granted["status"] == "REGISTERED"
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
    selected = fresh.select_registered(granted["manifest_id"], granted["manifest_digest"])
    assert selected["code"] == "NEXT_CHUNK_REQUIRED" and selected["committed_chunks"] == 0
    assert p05.history_hash() == initial_hash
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

    restarted = NativeBridge(c.interaction(session), session)
    recovered = restarted.select_registered(granted["manifest_id"], granted["manifest_digest"])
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
    import subprocess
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
    # Existing legacy/local behavior remains under the original local resource.
    lab.sql(f"update ielts_p064_private.enrollments set resource='{RESOURCE}',client='{CLIENT}' "
            f"where learner_id='{owner}' and installation_id='{installation}'")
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

    sub = Submission(installation, RESOURCE, CLIENT, bearer, execute)
    native = NativeBridge(DurableIngress(installation, session, bearer, lambda *args: call("A",*args),
        catalog, Reader(read_call), Corpus(ROOT,PIN,private_projection=True), resource=RESOURCE,
        client=CLIENT, request=request, opening_checkpoint=OPENING, submission=sub,
        lifecycle_policy=HOSTED_LIFECYCLE), session)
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
            return "APPROVE " + preview["proposal_digest"] + "\n"

    result = first_save(native, Reader(read_call), ScriptedFirst(), out,
                        catalog=catalog, owner=owner, installation=installation,
                        resource=RESOURCE, session=session, lifecycle_policy=HOSTED_LIFECYCLE)
    lab.check("fresh synthetic introduction and opening saved only after exact separate review",
              result["status"] == "FIRST_SAVE_VERIFIED" and result["revision"] == 2
              and int(lab.state(owner).split(":")[0]) == 2)
    lab.check("first-save path refuses non-fresh learner before another capture",
              first_save(native, Reader(read_call), ScriptedFirst(), out, catalog=catalog, owner=owner,
                         installation=installation, resource=RESOURCE, session=session, lifecycle_policy=HOSTED_LIFECYCLE)["code"] == "NOT_FRESH_LEARNER")
    lab.check("opening uses hosted lifecycle policy and introduction retains SRS policy",
              lab.sql(f"select string_agg(policy_version,',' order by commit_sequence) from learner_private.learning_events where learner_id='{owner}'")
              == HOSTED_LIFECYCLE + ",learning-policy-v1")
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


if __name__ == "__main__":
    qualify_first_save()
    main()
    qualify_recall()
    qualify_manual_save()
    qualify_save_readback()
