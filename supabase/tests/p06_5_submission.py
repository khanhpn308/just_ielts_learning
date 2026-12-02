"""Durable submission against real signed Auth sessions and restricted database logins."""
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from time import perf_counter
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo

import p03_http as lab
from consent import Settings, clock, scope_for
from corpus import Corpus
from evidence import EVIDENCE_NOTE, PIN, ROOT, Catalog, Rejected
from p05_http import history_hash
from p06_3_evidence import call, event_id, proposal, uid
from p06_3_evidence import sql_runtime as evidence_sql
from p06_4_consent import (
    CLIENT,
    OPENING,
    RESOURCE,
    enroll,
    literal,
    request,
    runtime_command,
    setup,
    sql_runtime,
    synthetic_open,
)
from planning import CLOCK, batches, canonical, digest
from retrieval import Reader
from submission import DurableIngress, Submission


def query(scope, operation, body):
    if operation == "execute_atomic":
        return f"select ielts_p065_private.execute_atomic_v1({literal(scope)},{literal(body)});"
    return f"select ielts_p065_private.request_v1({literal(scope)},{lab.sql_value(operation)},{literal(body)});"


def execute(scope, operation, body):
    result = sql_runtime("SAVE", query(scope, operation, body))
    if result.returncode:
        raise RuntimeError(result.stderr.splitlines()[0])
    return json.loads(result.stdout)


@contextmanager
def transaction(label, statement):
    with subprocess.Popen(runtime_command(label), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True, bufsize=1) as connection:
        try:
            connection.stdin.write(lab.config[f"P02_{label}_PASSWORD"] + "\n" + statement + "\n")
            connection.stdin.flush()
            yield connection
        finally:
            if not connection.stdin.closed:
                connection.stdin.close()


class Scenario:
    def __init__(self):
        self.bearer, self.owner = lab.token_for("A")
        self.foreign, self.foreign_owner = lab.token_for("B")
        self.installation = uid()
        self.teaching, self.practice, self.unresolved, self.large, self.bytewise, self.competition, self.fenced = [
            uid() for _ in range(7)
        ]
        for revision, session in enumerate((self.competition, self.unresolved, self.fenced)):
            opened = synthetic_open(session, revision)
            lab.approve(self.owner, opened)
            lab.submit(opened, self.bearer, "COMMITTED")
        self.legacy_receipt = opened["events"][0]["event_id"]
        setup(self.owner, self.installation, (
            self.teaching, self.practice, self.unresolved, self.large, self.bytewise, self.competition, self.fenced,
        ))
        enroll(self.owner, self.installation)
        lab.sql(f"insert into ielts_p065_private.lab_owners values ('{self.owner}','{self.installation}')")
        self.catalog = Catalog()
        source = literal(self.catalog.source | {"learner_id": self.owner, "source_ref_id": uid()})
        lab.sql("insert into learner_private.source_refs select "
                f"(jsonb_populate_record(null::learner_private.source_refs,{source})).*;")
        self.scope = scope_for(self.installation, RESOURCE, CLIENT, self.bearer)
        self.client = self.submission()
        self.settings = Settings(self.installation, RESOURCE, CLIENT, self.bearer, lambda *args: request(*args, label="SETTINGS"))

    def submission(self, *, bearer=None, transport=execute):
        return Submission(self.installation, RESOURCE, CLIENT, bearer or self.bearer, transport)

    def interaction(self, session):
        adapter = DurableIngress(self.installation, session, self.bearer, lambda *args: call("A", *args), self.catalog,
                                 Reader(lambda *_: None), Corpus(ROOT, PIN, private_projection=True),
                                 resource=RESOURCE, client=CLIENT, request=request, opening_checkpoint=OPENING,
                                 submission=self.client)
        adapter.learner_action(uid(), "open")
        return adapter

    def plan(self, adapter, action=None, *, text="End the session", automatic=False):
        if action is None:
            action = uid()
            adapter.learner_action(action, "message", text=text)
        preview = adapter.prepare_save(action, automatic=automatic)
        grant = adapter.confirm(uid(), preview["proposal_digest"], approved=True)
        lab.check("confirmed immutable plan is durably registered", grant.get("status") == "REGISTERED")
        reference = {"session_id": preview["session_id"], "manifest_id": grant["manifest_id"],
                     "manifest_digest": grant["manifest_digest"]}
        chunks = preview["manifest"]["batches"]
        return reference, chunks

    def revision(self):
        return int(lab.state(self.owner).split(":")[0])

    def transaction_state(self):
        return history_hash(), lab.sql("""
          select count(*) from ielts_p065_private.progress;
          select count(*) from ielts_p04_private.p04_observations;
        """)


def reconcile_via_native(adapter, reference):
    preview = adapter.prepare_manifest_reconciliation(reference, uid())
    assert preview["status"] == "CONFIRMATION_REQUIRED", preview
    return adapter.confirm_manifest_reconciliation(uid(), preview["proposal_digest"], approved=True)


def reconcile_activity_via_native(adapter, disposition, reason, *, activity_ids=None):
    preview = adapter.prepare_activity_reconciliation(uid(), disposition, reason, activity_ids=activity_ids)
    assert preview["status"] == "CONFIRMATION_REQUIRED", preview
    return adapter.confirm_activity_reconciliation(uid(), preview["proposal_digest"], approved=True)


def chunk(ref, chunks, index):
    return ref | {"chunk": index, "chunk_digest": chunks[index]["digest"]}


def failure(s, adapter, revision, intro, answer):
    prompt = adapter.learner_action(uid(), "begin_recall", introduction=intro)
    action = uid()
    observed = adapter.learner_action(action, "submit", exercise_id=prompt["exercise_id"], text=answer)["observation"]
    payload = {"entry_key": s.catalog.key, "assessment_kind": "review", "outcome": "failed",
               "assistance": "none", "new_context": False, "evidence": EVIDENCE_NOTE}
    response = adapter.validate(action, proposal(observed, "ITEM_ASSESSED", payload, revision))
    assert response["status"] == "VALIDATED"
    adapter.learner_action(uid(), "leave", exercise_id=prompt["exercise_id"])
    return observed


def mixed_and_recovery(s):
    adapter = s.interaction(s.teaching)
    presentation = adapter.learner_action(uid(), "present")
    capture = adapter.learner_action(uid(), "introduce", exercise_id=presentation["exercise_id"])["observation"]
    shape = proposal(capture, "ITEM_INTRODUCED", s.catalog.introduction, s.revision() + 1)
    invalid = deepcopy(shape)
    invalid["event"]["payload"]["sense_key"] = "mismatched-fixture-sense"
    lab.check("native validator rejects incompatible evidence", adapter.validate(capture["observation_id"], invalid)[
        "status"] == "REJECTED")
    proof = adapter.validate(capture["observation_id"], shape)
    lab.check("native P06.3 evidence is attested", proof["status"] == "VALIDATED")
    ref, chunks = s.plan(adapter)
    work = chunk(ref, chunks, 0)
    lab.check("one policy per batch and the sole close is last",
              [c["policy"] for c in chunks] == ["p03-synthetic-v1", "learning-policy-v1", "p03-synthetic-v1"]
              and chunks[-1]["document"]["events"][-1]["event_type"] == "SESSION_CLOSED")
    lab.check("final chunk waits for ordered verified predecessors",
              s.client.call("execute", chunk(ref, chunks, 2))["code"] == "PREDECESSOR_REQUIRED")
    lab.check("changed digest and manifest fields cannot change the stored document",
              s.client.call("execute", work | {"chunk_digest": "0" * 64})["code"] == "EXACT_CHUNK_REQUIRED"
              and s.client.call("execute", work | {"manifest_digest": "0" * 64})["code"] == "EXACT_MANIFEST_REQUIRED"
              and s.client.call("execute", work | {"manifest": {}})["code"] == "INVALID_REQUEST")
    lab.check("foreign owner, installation and study session cannot recover or execute a manifest",
              execute(s.scope | {"installation_id": uid()}, "read", ref)["status"] == "DENIED"
              and s.submission(bearer=s.foreign).read(ref)["status"] == "DENIED"
              and s.client.read(ref | {"session_id": s.practice})["status"] == "DENIED")
    compatible = chunks[0]["document"]
    lab.approve(s.owner, compatible)
    lab.check("direct historical RPC denies even an exact synthetic intent for the enrolled learner",
              lab.rpc("submit_learning_events", compatible, s.bearer)[0] == 403
              and lab.get_receipt(s.legacy_receipt, s.bearer)[0] == 200)

    before = s.transaction_state()
    with transaction("SAVE", "begin; select pg_backend_pid(); " + query(s.scope, "execute", work)) as connection:
        pid = int(connection.stdout.readline())
        assert json.loads(connection.stdout.readline())["status"] == "COMMITTED"
        assert lab.sql(f"select pg_terminate_backend({pid},5000)") == "t"
    lab.check("backend crash before commit rolls back ledger, projections and progress",
              s.transaction_state() == before and s.client.read(ref)["committed_chunks"] == 0)

    # A fault in the second policy chunk must undo the already-executed opening.
    before = s.transaction_state()
    lab.sql("""
      create function ielts_p065_private.atomic_fixture_fault() returns trigger language plpgsql as $atomic_fixture$
      begin
        if new.chunk = 1 then raise exception 'synthetic atomic fault' using errcode = 'P0301'; end if;
        return new;
      end $atomic_fixture$;
      create trigger atomic_fixture_fault after insert on ielts_p065_private.progress
      for each row execute function ielts_p065_private.atomic_fixture_fault();
    """)
    failed = execute(s.scope, "execute_atomic", ref)
    lab.check("atomic failure in second chunk rolls back the entire session and receipts",
              failed.get("code") == "ATOMIC_ROLLED_BACK" and s.transaction_state() == before
              and s.client.read(ref)["committed_chunks"] == 0)
    lab.sql("""
      drop trigger atomic_fixture_fault on ielts_p065_private.progress;
      drop function ielts_p065_private.atomic_fixture_fault();
    """)
    lab.check("atomic caller cannot inject identity or execute another installation",
              execute(s.scope, "execute_atomic", ref | {"owner_id": uid()})["code"] == "INVALID_ATOMIC_REFERENCE"
              and execute(s.scope | {"installation_id": uid()}, "execute_atomic", ref)["status"] == "DENIED")

    delayed = True

    def drop_response(scope, operation, body):
        nonlocal delayed
        result = execute(scope, operation, body)
        if operation == "execute" and delayed:
            assert result["status"] == "COMMITTED"
            delayed = False
            raise TimeoutError("synthetic response lost after the autocommit transaction")
        return result

    interrupted = s.submission(transport=drop_response).resume(ref)
    lab.check("lost committed response recovers the prefix by stable IDs",
              interrupted["status"] == "PARTIALLY_SAVED" and interrupted["committed_chunks"] == 1
              and interrupted["checkpoint"]["status"] == "active")
    lookup = s.client.call("receipt", {"session_id": s.teaching,
                                      "event_id": compatible["events"][0]["event_id"]})
    lab.check("exact event lookup returns PostgreSQL receipt metadata",
              lookup["status"] == "COMMITTED" and {k: v for k, v in lookup.items() if k != "status"}
              == interrupted["receipts"][0][0])
    lab.check("missing and unauthorized exact receipt are non-success",
              s.client.call("receipt", {"session_id": s.teaching, "event_id": uid()})["code"] == "RECEIPT_UNAVAILABLE"
              and s.submission(bearer=s.foreign).call("receipt", {"session_id": s.teaching,
                  "event_id": compatible["events"][0]["event_id"]})["status"] == "DENIED")

    step = chunk(ref, chunks, 1)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: s.client.call("execute", step), range(2)))
    lab.check("concurrent duplicate chunk commits once and preserves the identical receipt",
              {r["status"] for r in results} == {"COMMITTED", "ALREADY_COMMITTED"}
              and results[0]["receipts"] == results[1]["receipts"])

    def fail_readback(scope, operation, body):
        if operation == "read":
            raise OSError("isolated read-back fault")
        return execute(scope, operation, body)

    lab.check("an unavailable read-back cannot report closure",
              s.submission(transport=fail_readback).resume(ref)["status"] == "PENDING")
    progress_filter = f"manifest_id='{ref['manifest_id']}' and chunk=1"
    stored_digest = lab.sql(f"select encode(receipt_digest,'hex') from ielts_p065_private.progress where {progress_filter}")
    lab.sql(f"update ielts_p065_private.progress set receipt_digest=decode(repeat('00',32),'hex') where {progress_filter}")
    lab.check("a corrupted predecessor receipt digest blocks final closure",
              s.client.call("execute", chunk(ref, chunks, 2))["code"] == "RECEIPT_VERIFICATION_FAILED")
    lab.sql(f"update ielts_p065_private.progress set receipt_digest=decode('{stored_digest}','hex') where {progress_filter}")
    started = perf_counter()
    closed = s.submission().resume(ref)
    print(f"METRIC close plus two verified reads {(perf_counter() - started) * 1000:.1f} ms", flush=True)
    lab.check("restarted gateway verifies the exact closed session and all three receipts",
              closed["status"] == "CLOSED_VERIFIED" and closed["checkpoint"]["status"] == "closed"
              and closed["committed_chunks"] == 3 and not closed["curriculum"]
              and closed["unfinished"]["current_item"] == OPENING["current_item"]
              and closed["unfinished"]["next_action"] == OPENING["next_action"])
    action = uid()
    adapter.learner_action(action, "message", text="End the session")
    lab.check("repeated native session-end command recovers the exact previous completion",
              adapter.prepare_save(action) == closed)
    s.client.call("list", {"session_id": s.teaching})
    rotated, _ = lab.token_for("A")
    lab.sql(f"update ielts_p064_private.grants set expires_at=clock_timestamp()-interval '1 second' "
            f"where grant_id='{ref['manifest_id']}'")
    lab.check("current authorized session recovers exact historical receipts after grant expiry",
              s.submission(bearer=rotated).read(ref)["receipts"] == closed["receipts"]
              and s.submission(bearer=rotated).call("execute", step)["receipts"] == closed["receipts"][1])
    return event_id(capture["observation_id"])


def faults_and_srs(s, intro):
    assert s.settings.learner_action("enable", uid())["auto_save"]
    adapter = s.interaction(s.practice)
    first = failure(s, adapter, s.revision() + 1, intro, "cramming")
    last = failure(s, adapter, s.revision() + 2, intro, "I don't know")
    proposed = adapter.prepare_save(last["observation_id"], automatic=True)
    bad = deepcopy(proposed["manifest"])
    events = [event for part in bad["batches"] for event in part["document"]["events"]]
    del events[-1]["payload"]["evidence"]
    bad["batches"] = batches(s.practice, events)
    displayed = digest(bad)
    confirmation = uid()
    native = {"id": last["observation_id"], "kind": "auto", **{field: last[field] for field in CLOCK}}
    before = s.transaction_state()
    denial = s.client.call("authorize", {
        "session_id": s.practice, "grant_id": str(uuid5(UUID(confirmation), "p06-4-grant-v1:" + displayed)),
        "manifest": bad, "opening": adapter._opening, "action": native,
        "confirmation": {"id": confirmation, "decision": "approved", "proposal_digest": displayed},
    })
    lab.check("invalid second event with a recomputed manifest digest cannot register or change state",
              denial.get("code") == "EVENT_SCOPE_MISMATCH" and s.transaction_state() == before)
    ref, chunks = s.plan(adapter, last["observation_id"], automatic=True)
    assert len(chunks) == 2 and len(chunks[1]["document"]["events"]) == 2
    assert s.client.call("execute", chunk(ref, chunks, 0))["status"] == "COMMITTED"
    before = s.transaction_state()
    step = chunk(ref, chunks, 1)
    event = event_id(last["observation_id"])
    lab.sql(f"""
      create function learner_private.p065_fault_review() returns trigger language plpgsql as $$
      begin
        if new.event_id = '{event}' then raise exception 'synthetic projection fault' using errcode = 'P0301'; end if;
        return new;
      end $$;
      create trigger p065_fault_review after insert on learner_private.review_history
      for each row execute function learner_private.p065_fault_review();
    """)
    fault = s.client.call("execute", step)
    lab.check("failure in the second projector rolls back both events, SRS changes, proof bridge and progress",
              fault.get("code") == "BATCH_ROLLED_BACK" and fault.get("event_position") == 2
              and s.transaction_state() == before)
    lab.sql("""
      drop trigger p065_fault_review on learner_private.review_history;
      drop function learner_private.p065_fault_review();
      create function ielts_p065_private.p065_fault_constraint() returns trigger language plpgsql as $$
      begin raise exception 'synthetic deferred constraint failure' using errcode = '23503'; end $$;
      create constraint trigger p065_fault_constraint after insert on ielts_p065_private.progress
      deferrable initially deferred for each row execute function ielts_p065_private.p065_fault_constraint();
    """)
    lab.check("deferred constraint failure rolls back manifest progress and all canonical effects",
              s.client.call("execute", step)["code"] == "BATCH_ROLLED_BACK" and s.transaction_state() == before)
    lab.sql("""
      drop trigger p065_fault_constraint on ielts_p065_private.progress;
      drop function ielts_p065_private.p065_fault_constraint();
    """)
    bad = s.client.call("execute", step | {"document": {"events": [{"invalid": True}]}})
    lab.check("invalid replacement second event has no executable input slot",
              bad["code"] == "INVALID_REQUEST" and s.transaction_state() == before)
    completed = s.submission().resume(ref)
    items = [row for row in completed["outcomes"] if row["event_type"] == "ITEM_ASSESSED"]
    lab.check("standing-consent save keeps the session open and records two genuine same-day failures once",
              completed["fully_saved"] and completed["checkpoint"]["status"] == "active"
              and len(items) == 2 and all(row["outcome"] == "failed" for row in items)
              and sum(row["srs"]["counted_review"] for row in items) == 1
              and first["local_date"] == last["local_date"])
    lab.check("standing provenance is recorded on both committed chunks", lab.sql(f"""
      select count(*) from learner_private.learning_events
      where learner_id='{s.owner}' and session_id='{s.practice}' and consent_basis='standing'
    """) == "3")


def competing_and_stop(s):
    first = s.interaction(s.competition)
    ref, chunks = s.plan(first)
    other = s.interaction(s.practice)
    competing, other_chunks = s.plan(other)
    start = s.revision()
    with lab.profile_lock(s.owner):
        foreign = lab.batch(lab.event("SESSION_OPENED", 0, OPENING, session_id=uid(), zone=lab.zone_b))
        lab.approve(s.foreign_owner, foreign)
        lab.submit(foreign, s.foreign, "COMMITTED")
        lab.check("different owner commits while this owner's exact plan waits",
                  s.client.call("execute", chunk(ref, chunks, 0))["code"] == "VERIFY_BEFORE_RETRY")
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda args: s.client.call("execute", chunk(*args, 0)),
                                [(ref, chunks), (competing, other_chunks)]))
    lab.check("concurrent exact plans at one revision yield one commit and one explicit conflict",
              {r["status"] for r in results} == {"COMMITTED", "CONFLICT"} and s.revision() == start + 1)
    losing = ref if results[0]["status"] == "CONFLICT" else competing
    loser_adapter = first if losing == ref else other
    loser = reconcile_via_native(loser_adapter, losing)
    lab.check("reconciliation freezes the losing plan and preserves the authoritative checkpoint",
              loser["status"] == "CONFLICT" and loser["code"] == "RECONCILED"
              and loser["owner_revision"] == start + 1)
    winner = competing if losing == ref else ref
    lab.check("winner verifies closure from a distinct authenticated read",
              s.client.read(winner)["status"] == "CLOSED_VERIFIED")

    residual = first if losing == ref else other
    residual_session = losing["session_id"]
    open_ref, open_chunks = s.plan(residual)
    disable = {"action": {"id": uid(), "kind": "disable"}}
    revocation = f"begin; select ielts_p064_private.request_v1({literal(s.scope)},'disable',{literal(disable)});"
    with transaction("SETTINGS", revocation) as connection:
        assert json.loads(connection.stdout.readline())["auto_save"] is False
        lab.check("fresh batch cannot race through an uncommitted consent revocation",
                  s.client.call("execute", chunk(open_ref, open_chunks, 0))["code"] == "VERIFY_BEFORE_RETRY")
        connection.stdin.write("commit;\n")
        connection.stdin.flush()
    lab.check("revoked consent prevents fresh execution after the owner lock is released",
              s.client.call("execute", chunk(open_ref, open_chunks, 0))["code"] == "CONSENT_CHANGED")

    stop_ref, stop_chunks = s.plan(residual)
    stopped = residual.learner_action(uid(), "message", text="End the session without saving")
    lab.check("end-without-save preserves actual state and makes all unsaved session plans ineligible",
              stopped["status"] == "ENDED_WITHOUT_SAVE" and stopped["checkpoint"]["status"] == "active"
              and stopped["session_id"] == residual_session
              and s.client.call("execute", chunk(stop_ref, stop_chunks, 0))["code"] == "ENDED_WITHOUT_SAVE")

    fresh = s.interaction(residual_session)
    left, left_chunks = s.plan(fresh)
    right, right_chunks = s.plan(fresh)
    direct_close = left_chunks[0]["document"]
    lab.approve(s.owner, direct_close)
    lab.check("historical direct RPC cannot bypass final closure with a matching fixture intent",
              lab.rpc("submit_learning_events", direct_close, s.bearer)[0] == 403)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda args: s.client.call("execute", chunk(*args, 0)),
                                [(left, left_chunks), (right, right_chunks)]))
    lab.check("same-session competing closures produce one canonical close",
              {outcome["status"] for outcome in results} == {"COMMITTED", "CONFLICT"}
              and lab.sql(f"select count(*) from learner_private.learning_events "
                          f"where session_id='{residual_session}' and event_type='SESSION_CLOSED'") == "1")


def unsupported(s):
    adapter = s.interaction(s.unresolved)
    stale, stale_chunks = s.plan(adapter)
    target = f"learner_id='{s.owner}' and session_id='{s.unresolved}'"
    lab.sql(f"update learner_private.study_sessions set next_action='Changed fixture checkpoint' where {target}")
    conflict = s.client.call("execute", chunk(stale, stale_chunks, 0))
    lab.check("changed checkpoint conflicts independently of the owner revision",
              conflict["status"] == "CONFLICT" and conflict["code"] == "CHECKPOINT_CHANGED")
    lab.sql(f"update learner_private.study_sessions set next_action={lab.sql_value(OPENING['next_action'])} where {target}")
    ref, chunks = s.plan(adapter)
    reading = adapter.learner_action(uid(), "begin_reading")

    def fail_observe(scope, operation, body):
        if operation == "observe":
            raise OSError("capture failed before commit")
        return execute(scope, operation, body)

    adapter.submission = s.submission(transport=fail_observe)
    obs_id = uid()
    failed = adapter.learner_action(obs_id, "submit", text="Synthetic practice response.",
                                    exercise_id=reading["exercise_id"])
    lab.check("failed durable metadata capture rejects observation without advancing state",
              failed == {"status": "PENDING", "code": "CAPTURE_NOT_DURABLE"}
              and adapter.route()["status"] == "ASSESSMENT_CONTEXT_REQUIRED"
              and adapter.validate(obs_id, {})["code"] == "OBSERVATION_REQUIRED"
              and lab.sql(f"select count(*) from ielts_p065_private.observed where observation_id='{obs_id}'") == "0")
    try:
        adapter.learner_action(obs_id, "submit", text="Different response.", exercise_id=reading["exercise_id"])
    except Rejected as error:
        lab.check("failed capture retry rejects changed observation content",
                  error.result["code"] == "OBSERVATION_ALREADY_BOUND")
    else:
        raise AssertionError("changed content on failed capture retry was accepted")
    adapter.submission = s.client
    observed = adapter.learner_action(obs_id, "submit", text="Synthetic practice response.",
                                      exercise_id=reading["exercise_id"])["observation"]
    adapter.learner_action(uid(), "leave", exercise_id=reading["exercise_id"])

    dropped_observe = True

    def drop_observe(scope, operation, body):
        nonlocal dropped_observe
        result = execute(scope, operation, body)
        if operation == "observe" and dropped_observe:
            dropped_observe = False
            raise TimeoutError("observe response lost after commit")
        return result

    reading2 = adapter.learner_action(uid(), "begin_reading")
    adapter.submission = s.submission(transport=drop_observe)
    uncertain_id = uid()
    uncertain = adapter.learner_action(uncertain_id, "submit", text="Uncertain observe response.",
                                       exercise_id=reading2["exercise_id"])
    adapter.submission = s.client
    retried = adapter.learner_action(uncertain_id, "submit", text="Uncertain observe response.",
                                     exercise_id=reading2["exercise_id"])["observation"]
    lab.check("uncertain observe commit fails closed and exact retry preserves original timestamp",
              uncertain == {"status": "PENDING", "code": "CAPTURE_NOT_DURABLE"}
              and retried["observation_id"] == uncertain_id
              and lab.sql(
                  f"select observed_at = {lab.sql_value(retried['observed_at'])}::timestamptz "
                  f"from ielts_p065_private.observed where observation_id='{uncertain_id}'") == "t")
    adapter.learner_action(uid(), "leave", exercise_id=reading2["exercise_id"])

    action = uid()
    adapter.learner_action(action, "message", text="End the session")
    fresh = s.interaction(s.unresolved)
    fresh.learner_action(action, "message", text="End the session")
    pending = fresh.prepare_save(action)
    rejected = s.client.call("execute", chunk(ref, chunks, 0))
    resumed = s.submission().resume(ref)
    lab.check("late unsupported work blocks a previously authorized final close across restart",
              pending["reason"] == "REQUIRED_EVIDENCE_PENDING" and pending["manifest"] is None
              and rejected["code"] == "REQUIRED_EVIDENCE_PENDING"
              and resumed["status"] == "PENDING" and resumed["code"] == "REQUIRED_EVIDENCE_PENDING"
              and resumed["checkpoint"]["status"] == "active"
              and {row["observation_id"] for row in resumed["pending_observations"]} == {
                  observed["observation_id"], uncertain_id,
              })
    lab.check("admin and direct manifest table operations are denied to the runtime login",
              sql_runtime("SAVE", "select * from ielts_p065_private.manifests;").returncode != 0
              and sql_runtime("SAVE", "create table ielts_p065_private.unauthorized (n int);").returncode != 0
              and s.client.call("admin", {"session_id": s.unresolved})["status"] == "DENIED")


def bulk_attest(s, session, source, payload, count, intro=None):
    # Submit synthetic structural inputs through the same restricted SQL trust boundary.
    revision = s.revision() + 1
    statements = []
    for index in range(count):
        introduction = intro is None
        observation = {
            "version": "p06-3-observation-v1", "installation_id": s.installation, "owner_id": s.owner,
            "auth_session_id": s.scope["auth_session_id"], "session_id": session, "client": "p06-3-local-fixture",
            "observation_id": uid(), "exercise_id": uid(), "activity_ref": "VOC-AUTH-EDU-001",
            "source": source, "action": "introduce" if introduction else "encounter", "mode": "teaching",
            "medium": "text", **clock(ZoneInfo("Asia/Ho_Chi_Minh")),
        }
        event = proposal(
            observation, "ITEM_INTRODUCED" if introduction else "ITEM_REENCOUNTERED",
            payload if introduction else {"entry_key": payload["entry_key"], "evidence_type": "authored-reencounter"},
            revision + index,
        )["event"]
        intro = intro or event["event_id"]
        record = {"version": "p06-3-evidence-v1", "scope": "LEXICAL_INTRODUCTION" if introduction else "LEXICAL_ENCOUNTER",
                  "observation": observation, "event": event, "introduction_event_id": intro, "eligible": True}
        statements.append(f"select ielts_p063_private.attest_v1('{s.installation}','{s.owner}','{session}',"
                          f"'{s.scope['auth_session_id']}',{s.scope['jwt_expiry']},{literal(record)});")
    result = evidence_sql("A", "\n".join(statements))
    if result.returncode:
        raise RuntimeError(result.stderr.splitlines()[0])
    results = [json.loads(row) for row in result.stdout.splitlines()]
    assert len(results) == count and all(row["status"] == "VALIDATED" for row in results), [
        (row["status"], row.get("code")) for row in results if row["status"] != "VALIDATED"
    ]


def large_manifest(s, intro):
    adapter = s.interaction(s.large)
    bulk_attest(s, s.large, s.catalog.source, s.catalog.introduction, 101, intro)
    lab.check("restricted SQL evidence authority stores 101 distinct ordered synthetic encounters", True)
    ref, chunks = s.plan(adapter)
    lab.check("large verified session splits into 1 opening, 100 encounters, 1 encounter and 1 close",
              [len(c["document"]["events"]) for c in chunks] == [1, 100, 1, 1]
              and chunks == batches(s.large, [e for c in chunks for e in c["document"]["events"]]))
    started = perf_counter()
    for index in range(3):
        assert s.client.call("execute", chunk(ref, chunks, index))["status"] == "COMMITTED"
    print(f"METRIC 102-event prefix with transaction verification {(perf_counter() - started) * 1000:.1f} ms", flush=True)
    lab.sql(f"update ielts_p064_private.grants set expires_at=clock_timestamp()-interval '1 second' "
            f"where grant_id='{ref['manifest_id']}'")
    partial = s.client.call("execute", chunk(ref, chunks, 3))
    lab.check("expired suffix preserves all 102 committed receipts and denies the final closure",
              partial["status"] == "PARTIALLY_SAVED" and partial["code"] == "GRANT_EXPIRED"
              and sum(map(len, partial["receipts"])) == 102 and partial["checkpoint"]["status"] == "active")
    stopped = adapter.learner_action(uid(), "message", text="End the session without saving")
    lab.check("no-save reconciles the committed prefix without closing the session",
              stopped["status"] == "ENDED_WITHOUT_SAVE" and stopped["checkpoint"]["status"] == "active"
              and stopped["prior_submissions"][0]["committed_chunks"] == 3)
    fresh_large = s.interaction(s.large)
    retired = reconcile_via_native(fresh_large, ref)
    replacement, close = s.plan(fresh_large)
    assert len(close) == 1
    state = s.client.resume(replacement)
    lab.check("fresh authorization closes an explicitly reconciled prefix with no duplicate observations",
              retired["status"] == "CONFLICT" and retired["receipts"] == partial["receipts"]
              and state["status"] == "CLOSED_VERIFIED" and len(state["receipts"][0]) == 1
              and state["reconciled_predecessors"] == [{"manifest_id": ref["manifest_id"], "committed_chunks": 3}]
              and len(state["prior_observations"]) == 20)


def byte_manifest(s):
    adapter = s.interaction(s.bytewise)
    quotes = '"'
    source = s.catalog.source | {
        "source_path": quotes * 512, "source_id": quotes * 128, "unit_key": quotes * 128,
        "item_id": quotes * 128, "question_id": quotes * 128, "evidence_locator": quotes * 256,
    }
    private_source = literal(source | {"learner_id": s.owner, "source_ref_id": uid()})
    lab.sql("insert into learner_private.source_refs select "
            f"(jsonb_populate_record(null::learner_private.source_refs,{private_source})).*;")
    expression = "p065 byte fixture " + quotes * 350
    payload = s.catalog.introduction | {
        "expression": expression, "normalized_expression": expression,
    }
    # Read the unchanged vocabulary payload so the fixture follows the same normalizer and sense shape.
    payload["entry_key"] = expression + "|" + payload["pos"] + "|" + payload["sense_key"]
    bulk_attest(s, s.bytewise, source, payload, 94)
    ref, chunks = s.plan(adapter)
    lexical = [part for part in chunks if part["policy"] == "learning-policy-v1"]
    lab.check("real manifest splits under the UTF-8 byte ceiling with fewer than 100 lexical events",
              len(lexical) == 2 and sum(len(p["document"]["events"]) for p in lexical) == 94
              and all(len(canonical(p["document"])) <= 262144 for p in lexical))
    before = s.revision()
    state = execute(s.scope, "execute_atomic", ref)
    lab.check("one atomic SQL invocation persists all byte-limited chunks and final closure",
              state["status"] == "ATOMIC_SAVE_VERIFIED" and state["engine_status"] == "CLOSED_VERIFIED"
              and state["write_performed"] and sum(map(len, state["receipts"])) == 96
              and s.revision() == before + 96)
    stable = s.transaction_state()
    retry = execute(s.scope, "execute_atomic", ref)
    lab.check("atomic retry returns identical verified receipts without another write",
              retry["status"] == "ATOMIC_SAVE_VERIFIED" and retry["already_saved"]
              and not retry["write_performed"] and retry["receipts"] == state["receipts"]
              and s.transaction_state() == stable)


def activity_fence_recovery(s):
    adapter = s.interaction(s.fenced)
    ref, chunks = s.plan(adapter)

    def fail_activity(scope, operation, body):
        if operation == "activity":
            raise OSError("activity coordination unavailable")
        return execute(scope, operation, body)

    adapter.submission = s.submission(transport=fail_activity)
    fenced_fail = adapter.learner_action(uid(), "begin_reading")
    lab.check("unavailable durable activity coordination fails closed before presenting work",
              fenced_fail == {"status": "PENDING", "code": "ACTIVITY_NOT_DURABLE"}
              and adapter._exercise is None)

    adapter.submission = s.client
    reading = adapter.learner_action(uid(), "begin_reading")

    def fail_observe(scope, operation, body):
        if operation == "observe":
            raise OSError("capture failed before commit")
        return execute(scope, operation, body)

    adapter.submission = s.submission(transport=fail_observe)
    obs_id = uid()
    failed = adapter.learner_action(obs_id, "submit", text="Synthetic fence response.",
                                    exercise_id=reading["exercise_id"])
    lab.check("failed pre-commit observe after authorized manifest returns CAPTURE_NOT_DURABLE with zero observed rows",
              failed == {"status": "PENDING", "code": "CAPTURE_NOT_DURABLE"}
              and lab.sql(f"select count(*) from ielts_p065_private.observed where session_id='{s.fenced}'") == "0"
              and lab.sql(f"select count(*) from ielts_p065_private.activity_fences where session_id='{s.fenced}' "
                          "and reconciled_at is null") == "2")

    # Restart the gateway immediately without retrying the failed observation.
    restarted = s.submission()
    blocked_exec = restarted.call("execute", chunk(ref, chunks, 0))
    blocked_resume = restarted.resume(ref)
    fresh = s.interaction(s.fenced)
    replan_action = uid()
    fresh.learner_action(replan_action, "message", text="End the session")
    blocked_prepare = fresh.prepare_save(replan_action)
    lab.check("restarted gateway blocks prior final close and replanning despite zero observed rows",
              blocked_exec["status"] == "PENDING" and blocked_exec["code"] == "ACTIVITY_RECONCILIATION_REQUIRED"
              and blocked_resume["status"] == "PENDING" and blocked_resume["code"] == "ACTIVITY_RECONCILIATION_REQUIRED"
              and blocked_resume["checkpoint"]["status"] == "active"
              and blocked_prepare["status"] == "PENDING"
              and blocked_prepare["reason"] == "ACTIVITY_RECONCILIATION_REQUIRED"
              and blocked_prepare["manifest"] is None
              and lab.sql(f"select count(*) from learner_private.learning_events "
                          f"where session_id='{s.fenced}' and event_type='SESSION_CLOSED'") == "0")

    bare_reconcile = s.client.call("reconcile", ref | {"action_id": uid()})
    lab.check("bare UUID reconcile cannot retire a manifest or clear unresolved activity",
              bare_reconcile.get("code") == "INVALID_REQUEST"
              and lab.sql(f"select count(*) from ielts_p065_private.session_activities where session_id='{s.fenced}' "
                          "and state not in ('ACCOUNTED','QUALIFIED_DEFERRED','REJECTED')") == "2")

    reconciled = reconcile_via_native(fresh, ref)
    still_blocked = fresh.prepare_save(replan_action)
    lab.check("manifest reconciliation retires only the plan and leaves unresolved activity pending",
              reconciled["status"] == "CONFLICT" and reconciled["code"] == "RECONCILED"
              and still_blocked["status"] == "PENDING"
              and still_blocked["reason"] == "ACTIVITY_RECONCILIATION_REQUIRED"
              and still_blocked["manifest"] is None)

    deferred = reconcile_activity_via_native(fresh, "defer", "LEARNER_ABANDONED_DRAFT")
    ref2, close_chunks = s.plan(fresh, replan_action)
    assert len(close_chunks) == 1
    closed = s.submission().resume(ref2)
    lab.check("qualified learner deferral unblocks replanned closure while keeping prior suffix retired and metadata intact",
              deferred["status"] == "OK" and deferred["disposition"] == "defer"
              and closed["status"] == "CLOSED_VERIFIED"
              and len(closed["excluded"]) >= 2
              and lab.sql(f"select count(*) from ielts_p065_private.activity_fences where session_id='{s.fenced}' "
                          "and reconciled_at is null") == "0"
              and lab.sql(f"select count(*) from ielts_p065_private.session_activities where session_id='{s.fenced}' "
                          "and state='QUALIFIED_DEFERRED'") == "2")

    try:
        fresh.learner_action(uid(), "begin_reading")
    except Rejected as error:
        lab.check("closed session rejects new learning activity before presentation",
                  error.result["status"] == "DENIED" and fresh._exercise is None)
    else:
        raise AssertionError("new learning activity was accepted after session closure")

    def deny_observe(scope, operation, body):
        if operation == "observe":
            return {"status": "DENIED", "code": "SESSION_ALREADY_CLOSED"}
        return execute(scope, operation, body)

    # Verify an authoritative DENIED response on observe rejects without caching a retry.
    active = s.interaction(s.unresolved)
    active_reading = active.learner_action(uid(), "begin_reading")
    active.submission = s.submission(transport=deny_observe)
    rejected_obs = uid()
    try:
        active.learner_action(rejected_obs, "submit", text="Denied observation.",
                              exercise_id=active_reading["exercise_id"])
    except Rejected as error:
        lab.check("authoritative observe denial rejects without caching retry state",
                  error.result == {"status": "DENIED", "code": "SESSION_ALREADY_CLOSED"}
                  and rejected_obs not in active._capture_retries)
    else:
        raise AssertionError("denied observe response was not rejected")


def main():
    scenario = Scenario()
    intro = mixed_and_recovery(scenario)
    faults_and_srs(scenario, intro)
    competing_and_stop(scenario)
    unsupported(scenario)
    activity_fence_recovery(scenario)
    large_manifest(scenario, intro)
    byte_manifest(scenario)
    logs = subprocess.run(lab.compose + ["logs", "--no-color", "db", "auth", "rest"],
                          capture_output=True, text=True, check=True, timeout=10).stdout
    lab.check("service logs omit credentials, bearer tokens and private evidence canaries",
              not any(value in logs for value in [
                  *lab.sensitive, OPENING["next_action"], "Synthetic practice response.", "Synthetic fence response.",
              ]))
    print("METRIC private manifest and progress bytes " + lab.sql("""
      select sum(pg_column_size(g.manifest)), sum(pg_column_size(m))
      from ielts_p064_private.grants g join ielts_p065_private.manifests m
        on (g.learner_id,g.grant_id)=(m.learner_id,m.manifest_id);
      select sum(pg_column_size(p)) from ielts_p065_private.progress p;
    """).replace("\n", " "), flush=True)


if __name__ == "__main__":
    main()
