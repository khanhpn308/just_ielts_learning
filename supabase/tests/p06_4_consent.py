"""Verify P06.4 on a disposable GoTrue, PostgreSQL and PostgREST installation."""
import json
import subprocess
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path

import p03_http as lab
import p05_http as p05
from consent import SaveIngress, Settings, resolve_session, scope_for
from corpus import Corpus
from evidence import PIN, ROOT, Catalog
from jsonschema import Draft202012Validator
from p06_3_evidence import ROLES, call, event_id, proposal, uid
from planning import batches, digest, prepare
from referencing import Resource
from retrieval import Reader

CLIENT = "p06-4-native-fixture"
RESOURCE = "urn:ielts:p06-4:local"
LOGINS = {"SAVE": "ielts_p064_lab_save", "SETTINGS": "ielts_p064_lab_settings"}
OPENING = {"skill": "vocabulary", "activity_type": "isolated", "environment": "local",
           "current_item": "VOC-AUTH-EDU-001", "next_action": "Continue the reviewed activity."}


def runtime_command(label):
    return lab.compose + ["exec", "-T", "db", "sh", "-c",
                             ('IFS= read -r PGPASSWORD && export PGPASSWORD && '
                             'exec psql -h 127.0.0.1 -X -Atq -U "$1" -d postgres -v ON_ERROR_STOP=1'),
                             "sh", LOGINS[label]]


def sql_runtime(label, statement):
    return subprocess.run(runtime_command(label), input=lab.config[f"P02_{label}_PASSWORD"] + "\n" + statement,
                          capture_output=True, text=True, timeout=10, check=False)


def literal(document):
    return lab.sql_value(json.dumps(document, ensure_ascii=False, allow_nan=False)) + "::jsonb"


def request(scope, operation, body, label="SAVE"):
    query = f"select ielts_p064_private.request_v1({literal(scope)},{lab.sql_value(operation)},{literal(body)});"
    completed = sql_runtime(label, query)
    if completed.returncode:
        if completed.stderr.startswith("ERROR:  private save authority denied"):
            return {"status": "DENIED"}
        raise RuntimeError(completed.stderr)
    return json.loads(completed.stdout)


def setup(owner, installation, sessions):
    for label, role in LOGINS.items():
        password = lab.sql_value(lab.config[f"P02_{label}_PASSWORD"])
        lab.sql(f"create role {role} login inherit nobypassrls nocreatedb nocreaterole password {password};"
                f"grant ielts_p064_{label.lower()} to {role} with inherit true, set false;")
    role = ROLES["A"]
    password = lab.sql_value(lab.config["P02_EVIDENCE_A_PASSWORD"])
    lab.sql(f"create role {role} login inherit nobypassrls nocreatedb nocreaterole password {password}; "
            f"grant ielts_p063_ingress to {role} with inherit true, set false;")
    for session in sessions:
        lab.sql(f"insert into ielts_p063_private.contexts values ('{role}', '{installation}', '{owner}', "
                f"'{session}', 'Asia/Ho_Chi_Minh');")


def enroll(owner, installation):
    lab.sql(f"insert into ielts_p064_private.enrollments values ('{owner}','{installation}',"
            f"'{RESOURCE}','{CLIENT}','{LOGINS['SAVE']}','{LOGINS['SETTINGS']}');")


def endpoint_args(report, grant, chunk=0):
    return {"session_id": report["session_id"], "grant_id": grant["grant_id"],
            "manifest_digest": report["proposal_digest"],
            "document": report["manifest"]["batches"][chunk]["document"]}


def synthetic_open(session_id, revision, skill="vocabulary"):
    return lab.batch(lab.event("SESSION_OPENED", revision, OPENING | {"skill": skill}, session_id=session_id))


def private_opening_and_dedup(bearer, owner, catalog, fixture):
    from p04_http import attest

    installation, existing, unsaved, paused = (uid() for _ in range(4))
    zone = "Pacific/Auckland"
    for session in (existing, unsaved, paused):
        lab.sql(f"insert into ielts_p063_private.contexts values ('{ROLES['A']}', '{installation}', '{owner}', "
                f"'{session}', '{zone}');")
    for batch in (
        lab.batch(lab.event("SESSION_OPENED", 0, OPENING, zone=zone, session_id=existing)),
        lab.batch(lab.event("SESSION_OPENED", 1, OPENING, zone=zone, session_id=paused)),
        lab.batch(lab.event("SESSION_PAUSED", 2, {"current_item": OPENING["current_item"]},
                            time_offset=1, zone=zone, session_id=paused)),
    ):
        lab.approve(owner, batch)
        lab.submit(batch, bearer, "COMMITTED")

    def interaction(session):
        tutor = SaveIngress(installation, session, bearer, lambda *args: call("A", *args), catalog,
                            Reader(lambda *_: None), Corpus(ROOT, PIN, private_projection=True),
                            resource=RESOURCE, client=CLIENT, request=request, opening_checkpoint=OPENING)
        receipt = tutor.learner_action(uid(), "open")["observation"]
        return tutor, receipt

    saved, _ = interaction(existing)
    presentation = saved.learner_action(uid(), "present")
    taught = saved.learner_action(uid(), "introduce", exercise_id=presentation["exercise_id"])["observation"]
    candidate = proposal(taught, "ITEM_INTRODUCED", catalog.introduction, 3)
    assert saved.validate(taught["observation_id"], candidate)["status"] == "VALIDATED"
    intro = event_id(taught["observation_id"])
    source = literal(catalog.source | {"learner_id": owner, "source_ref_id": uid()})
    lab.sql(f"insert into learner_private.source_refs select "
            f"(jsonb_populate_record(null::learner_private.source_refs,{source})).*;")
    attest(owner, candidate["event"], intro, observation=taught["observation_id"])
    committed = {"batch_id": uid(), "events": [candidate["event"]]}
    lab.approve(owner, committed)
    lab.submit(committed, bearer, "COMMITTED")
    enroll(owner, installation)
    before = p05.history_hash()

    action_id = uid()
    saved.learner_action(action_id, "message", text="Save my progress")
    result = saved.prepare_save(action_id)
    lab.check("manual planning deduplicates exact already committed observation identities",
              result["status"] == "NO_NEW_OBSERVATIONS" and result["already_committed"] == [intro])

    private, opening = interaction(unsaved)
    presentation = private.learner_action(uid(), "present")
    outcome = private.learner_action(uid(), "encounter", exercise_id=presentation["exercise_id"],
                                      introduction=intro)["observation"]
    encountered = proposal(outcome, "ITEM_REENCOUNTERED",
                            {"entry_key": catalog.key, "evidence_type": "authored-reencounter"}, 5)
    assert private.validate(outcome["observation_id"], encountered)["status"] == "VALIDATED"
    action_id = uid()
    private.learner_action(action_id, "message", text="Kết thúc buổi học hôm nay")
    report = private.prepare_save(action_id)
    plan = report["manifest"]
    stream = [event for chunk in plan["batches"] for event in chunk["document"]["events"]]
    lab.check("privately opened session binds authoritative absence and puts real opening before observations",
              plan["initial_session_revision"] is None and plan["session_id"] == unsaved
              and [chunk["policy"] for chunk in plan["batches"]] == fixture["mixed_policy"]["expected_run_order"]
              and [event["expected_revision"] for event in stream] == [4, 5, 6]
              and stream[0]["observed_at"] == opening["observed_at"]
              and stream[1]["observed_at"] == outcome["observed_at"]
              and stream[-1]["event_id"] == plan["close_event_id"])
    grant = private.confirm(uid(), report["proposal_digest"], approved=True)
    assert grant["status"] == "AUTHORIZED_PENDING", (grant.get("status"), grant.get("code"))
    scope = scope_for(installation, RESOURCE, CLIENT, bearer)
    lab.check("private opening remains pending through the guarded submission boundary",
              request(scope, "check_submission", endpoint_args(report, grant))["code"] == "DURABLE_MANIFEST_REQUIRED")

    action_id = uid()
    saved.learner_action(action_id, "message", text="Pause the session and save progress")
    retention = saved.prepare_save(action_id)
    pause = retention["manifest"]["batches"][0]["document"]["events"][0]
    pause_grant = saved.confirm(uid(), retention["proposal_digest"], approved=True)
    lab.check("explicit pause-and-save permits only the final pause for this unchanged checkpoint",
              pause["event_type"] == "SESSION_PAUSED" and pause_grant["status"] == "AUTHORIZED_PENDING"
              and request(scope, "check_submission", endpoint_args(retention, pause_grant))["code"] ==
              "PERSISTENCE_UNAVAILABLE"
              and retention["unfinished"]["current_item"] == OPENING["current_item"])
    paused_interaction, _ = interaction(paused)
    action_id = uid()
    paused_interaction.learner_action(action_id, "message", text="Let's call it a day")
    ending = paused_interaction.prepare_save(action_id)
    lab.check("a paused session with no new observations prepares one close and never fabricates a resume",
              len(ending["manifest"]["required_event_ids"]) == 1 and ending["checkpoint"]["status"] == "paused"
              and ending["manifest"]["close_event_id"] == ending["manifest"]["required_event_ids"][0])
    lab.check("private opening, pause and close preparation leave prior canonical history unchanged",
              before == p05.history_hash())

def main():
    a, owner = lab.token_for("A")
    b, foreign_owner = lab.token_for("B")
    other_auth, _ = lab.token_for("A")
    installation, persisted, other, unsaved, empty, unresolved = (uid() for _ in range(6))
    # Seed real authoritative session records through the historical RPC before enrollment.
    first = synthetic_open(persisted, 0)
    second = synthetic_open(other, 1, "reading")
    for batch in (first, second):
        lab.approve(owner, batch)
        lab.submit(batch, a, "COMMITTED")
    setup(owner, installation, (persisted, unsaved, empty, unresolved))
    enroll(owner, installation)
    before = p05.history_hash()
    scope = scope_for(installation, RESOURCE, CLIENT, a)
    catalog = Catalog()

    def interaction(session_id, native_request=request, **kwargs):
        adapter = SaveIngress(installation, session_id, a, lambda *args: call("A", *args), catalog,
                              Reader(lambda *_: None), Corpus(ROOT, PIN, private_projection=True),
                              resource=RESOURCE, client=CLIENT, request=native_request, opening_checkpoint=OPENING, **kwargs)
        adapter.learner_action(uid(), "open")
        return adapter

    def say(adapter, text):
        action_id = uid()
        adapter.learner_action(action_id, "message", text=text)
        return action_id

    def intro(adapter, revision):
        presentation = adapter.learner_action(uid(), "present")
        actual = adapter.learner_action(uid(), "introduce", exercise_id=presentation["exercise_id"])["observation"]
        outcome = adapter.validate(actual["observation_id"], proposal(actual, "ITEM_INTRODUCED", catalog.introduction,
                                                                     revision))
        lab.check("real learner encounter with pinned lexical source is attested", outcome["status"] == "VALIDATED")
        return actual

    def reconcile_prior(session):
        expected = first["events"][0]["event_id"]
        status, receipt = lab.get_receipt(expected, a)
        return "PRIOR_SAVE_VERIFIED" if session == persisted and status == 200 and receipt["event_id"] == expected else "UNKNOWN"

    adapter = interaction(persisted, receipts=reconcile_prior)
    evidence = intro(adapter, 2)
    lab.check("no save intent rejects", adapter.prepare_save(uid())["code"] == "ACTION_NOT_AUTHORIZED")
    forged = say(adapter, "What should I study next?")
    adapter.route({"name": "SAVE_PROGRESS", "scope": {"consent": True}})
    lab.check("fabricated model consent never creates an action",
              adapter.prepare_save(forged)["code"] == "ACTION_NOT_AUTHORIZED")
    for text in ('"End the session"', "If I end the session, what happens?", "Finish exercise 1"):
        lab.check("quoted, hypothetical or exercise-only command does not authorize",
                  adapter.prepare_save(say(adapter, text))["code"] == "ACTION_NOT_AUTHORIZED")
    lab.check("ambiguous authoritative selection requires a choice",
              resolve_session(request, scope, {})["status"] == "SELECT_SESSION"
              and resolve_session(request, scope, {"skill": "reading"})["session_id"] == other)
    lab.check("foreign owner, wrong resource and wrong client are denied",
              all(request(context, "snapshot", {"session_id": persisted})["status"] == "DENIED" for context in (
                  scope | {"owner_id": foreign_owner}, scope | {"resource": "cross-resource"},
                  scope | {"client": "another-client"})))
    lab.check("foreign learner signed session cannot be reused under the local login",
              request(scope_for(installation, RESOURCE, CLIENT, b), "snapshot",
                      {"session_id": persisted})["status"] == "DENIED")

    mode = say(adapter, "Save my progress")
    manual = adapter.prepare_save(mode)
    lab.check("manual save prepares one homogeneous lexical batch and leaves the checkpoint open",
              manual["checkpoint"]["status"] == "active" and len(manual["manifest"]["batches"]) == 1
              and manual["manifest"]["close_event_id"] is None)
    lab.check("unavailable or declined confirmation issues no grant",
              adapter.confirm(uid(), manual["proposal_digest"], approved=False)["code"] == "CONFIRMATION_REQUIRED"
              and lab.sql("select count(*) from ielts_p064_private.grants;") == "0")
    manual = adapter.prepare_save(mode)
    lab.check("changed confirmation digest creates no authority",
              adapter.confirm(uid(), "f" * 64, approved=True)["code"] == "CONFIRMATION_MISMATCH")
    manual = adapter.prepare_save(mode)
    grant = adapter.confirm(uid(), manual["proposal_digest"], approved=True)
    assert grant.get("status") == "AUTHORIZED_PENDING", (grant.get("status"), grant.get("code"))
    lab.check("authenticated explicit manual intent and exact confirmation issue a bounded preparation grant",
              grant["status"] == "AUTHORIZED_PENDING" and grant["write_authorized"] is False)
    args = endpoint_args(manual, grant)
    check = lambda body=args, context=scope: request(context, "check_submission", body)
    lab.check("homogeneous plan reaches the guarded submission decision and remains pending",
              check()["code"] == "PERSISTENCE_UNAVAILABLE")
    changed = deepcopy(args)
    changed["document"]["events"][0]["payload"]["meaning_vi"] = "changed"
    lab.check("changed exact document is rejected", check(changed)["code"] == "EXACT_DOCUMENT_REQUIRED")
    lab.check("wrong learning session and wrong signed Auth session are rejected",
              check(args | {"session_id": other})["code"] == "GRANT_SCOPE_MISMATCH"
              and check(context=scope_for(installation, RESOURCE, CLIENT, other_auth))["code"] == "GRANT_SCOPE_MISMATCH")
    lab.sql(f"update ielts_p064_private.grants set expires_at = clock_timestamp() - interval '1 second'"
            f" where grant_id = '{grant['grant_id']}';")
    lab.check("expired grant rejects", check()["code"] == "GRANT_INACTIVE")

    end_action = say(adapter, "Finish today's lesson")
    ending = adapter.prepare_save(end_action)
    closing = ending["manifest"]
    lab.check("genuine natural-language end intent prepares an ordered, homogeneous-per-chunk mixed plan",
              [batch["policy"] for batch in closing["batches"]] == ["learning-policy-v1", "p03-synthetic-v1"]
              and closing["required_event_ids"][-1] == closing["close_event_id"]
              and [ev["event_type"] for batch in closing["batches"] for ev in batch["document"]["events"]]
              == ["ITEM_INTRODUCED", "SESSION_CLOSED"]
              and ending["unfinished"]["next_action"] == OPENING["next_action"])
    lab.check("same snapshot and action produce a byte-stable plan",
              ending == adapter.prepare_save(end_action))
    corrupted = deepcopy(closing)
    corrupted["evidence"][0]["id"] = uid()
    observed_at = datetime.now(UTC).isoformat()
    bad_body = {"session_id": persisted, "grant_id": uid(), "manifest": corrupted,
                "action": {"id": end_action, "kind": "session_end", "observed_at": observed_at},
                "confirmation": {"id": uid(), "decision": "approved", "proposal_digest": digest(corrupted)}}
    lab.check("private authority independently rejects invalid evidence reference",
              request(scope, "issue", bad_body)["code"] == "EVIDENCE_MISMATCH")
    bad_revision = deepcopy(bad_body)
    bad_revision["manifest"]["initial_owner_revision"] += 1
    lab.check("wrong expected owner revision rejects even with executable role",
              request(scope, "issue", bad_revision)["code"] == "SNAPSHOT_CHANGED")
    end_grant = adapter.confirm(uid(), ending["proposal_digest"], approved=True)
    lab.check("bound mixed manifest stays pending and no chunk can execute",
              end_grant["status"] == "AUTHORIZED_PENDING"
              and all(check(endpoint_args(ending, end_grant, index))["code"] == "DURABLE_MANIFEST_REQUIRED"
                      for index in range(2)))

    direct = closing["batches"][-1]["document"]
    lab.approve(owner, direct)
    lab.check("direct historical RPC denies an exact synthetic closure grant for an enrolled owner",
              lab.rpc("submit_learning_events", direct, a)[1]["code"] == "STALE_REVISION")
    bypass = deepcopy(direct)
    bypass["batch_id"] = uid()
    bypass["events"][0]["expected_revision"] = 2
    lab.approve(owner, bypass)
    lab.check("historical closure bypass is blocked even with current revision and exact fixture authorization",
              lab.rpc("submit_learning_events", bypass, a)[0] == 403)
    lab.check("historical exact retry and receipt access are still available",
              lab.submit(first, a, "ALREADY_COMMITTED")["status"] == "ALREADY_COMMITTED")

    settings_request = lambda *args: request(*args, label="SETTINGS")
    settings = Settings(installation, RESOURCE, CLIENT, a, settings_request)
    lab.check("manual and end modes are available by policy with Auto-save off",
              settings.learner_action("state") == {"status": "OK", "auto_save": False, "manual": True,
                                                    "session_end": True, "consent_version": 0}
              and adapter.prepare_save(evidence["observation_id"], automatic=True)["code"] == "AUTO_SAVE_DISABLED")
    lab.check("the save login cannot change consent and the settings login cannot issue grants",
              request(scope, "enable", {"action": {"id": uid(), "kind": "enable"}})["status"] == "DENIED"
              and settings_request(scope, "issue", bad_body)["status"] == "DENIED")
    enable_id = uid()
    enabled = settings.learner_action("enable", enable_id)
    lab.check("authenticated explicit settings opt-in is versioned and retries do not increment it",
              enabled["auto_save"] and enabled["consent_version"] == 1
              and settings.learner_action("enable", enable_id) == enabled)
    auto = adapter.prepare_save(evidence["observation_id"], automatic=True)
    auto_grant = adapter.confirm(uid(), auto["proposal_digest"], approved=True)
    auto_args = endpoint_args(auto, auto_grant)
    lab.check("standing consent prepares only exact observed outcomes and never closes",
              auto["manifest"]["mode"] == "auto" and auto["manifest"]["close_event_id"] is None
              and check(auto_args)["code"] == "PERSISTENCE_UNAVAILABLE")
    # Read the settings result while its transaction still holds the owner lock.
    disable_id = uid()
    disable = "begin; select ielts_p064_private.request_v1(" + (
        f"{literal(scope)},'disable',{literal({'action': {'id': disable_id, 'kind': 'disable'}})});"
    )
    with subprocess.Popen(runtime_command("SETTINGS"), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True) as revoking:
        try:
            revoking.stdin.write(lab.config["P02_SETTINGS_PASSWORD"] + "\n" + disable + "\n")
            revoking.stdin.flush()
            assert json.loads(revoking.stdout.readline())["auto_save"] is False
            lab.check("submission and historical RPC contend on the actual consent owner lock",
                      check(auto_args)["code"] == "RETRY_TRANSACTION"
                      and lab.rpc("submit_learning_events", bypass, a)[1]["code"] == "RETRY_TRANSACTION")
            revoking.stdin.write("commit;\n")
        finally:
            revoking.stdin.close()
        assert revoking.wait(timeout=10) == 0
    lab.check("revoking consent serializes before the retry and disallows the prior grant",
              check(auto_args)["code"] == "GRANT_INACTIVE"
              and lab.rpc("submit_learning_events", bypass, a)[0] == 403
              and not settings.learner_action("state")["auto_save"]
              and settings.learner_action("state")["consent_version"] == 2)
    lab.check("old opt-in retry cannot restore revoked consent",
              not settings.learner_action("enable", enable_id)["auto_save"])

    settings.learner_action("enable", uid())
    auto = adapter.prepare_save(evidence["observation_id"], automatic=True)
    # One native action binds at most one grant, even after a consent change.
    lab.check("old observation action cannot mint a replacement grant after consent changes",
              adapter.confirm(uid(), auto["proposal_digest"], approved=True)["code"] == "ACTION_ALREADY_USED")
    stop_guard = say(adapter, "Save my progress")
    preview = adapter.prepare_save(stop_guard)
    outstanding = adapter.confirm(uid(), preview["proposal_digest"], approved=True)
    stopped = adapter.learner_action(uid(), "message", text="End the session without saving")
    lab.check("no-save overrides standing consent, revokes outstanding grants and preserves stored checkpoint",
              stopped["status"] == "ENDED_WITHOUT_SAVE" and stopped["prior_submission"] == "PRIOR_SAVE_VERIFIED"
              and stopped["checkpoint"]["status"] == "active"
              and stopped["checkpoint"]["revision"] == 1 and check(endpoint_args(preview, outstanding))["code"] == "GRANT_INACTIVE"
              and adapter.prepare_save(evidence["observation_id"], automatic=True)["code"] == "INTERACTION_ENDED")

    privately_opened = interaction(unsaved)
    # A distinct introduction proof has owner-level uniqueness, so use a genuine later encounter.
    present = privately_opened.learner_action(uid(), "present")
    encounter = privately_opened.learner_action(uid(), "encounter", exercise_id=present["exercise_id"],
                                                 introduction=manual["manifest"]["required_event_ids"][0])
    lab.check("uncommitted introduction dependency remains pending rather than inventing an opening/session",
              encounter["status"] == "OBSERVED")
    pending = privately_opened.prepare_save(say(privately_opened, "Kết thúc buổi học hôm nay"))
    lab.check("unsupported mandatory event blocks closure", pending["reason"] == "REQUIRED_EVIDENCE_PENDING"
              and pending["manifest"] is None)
    blank = interaction(empty)
    lab.check("a genuine end request does not create an empty session",
              blank.prepare_save(say(blank, "End the session"))["reason"] == "NO_OBSERVED_SESSION_WORK")
    stop_calls = []

    def track_stop(*args):
        stop_calls.append(args[1])
        return request(*args)

    unknown = interaction(unresolved, native_request=track_stop, receipts=lambda _: "UNKNOWN")
    reading = unknown.learner_action(uid(), "begin_reading")
    lab.check("no-save during a protected exercise makes zero checkpoint or receipt calls",
              unknown.learner_action(uid(), "message", text="End the session without saving")["status"]
              == "END_WITHOUT_SAVE_PENDING" and not stop_calls)
    lab.check("no-save reconciles any in-flight request before reporting its disposition",
              unknown.learner_action(uid(), "leave", exercise_id=reading["exercise_id"])["status"]
              == "RECEIPT_RECONCILIATION_REQUIRED" and stop_calls == ["stop"])

    planner_fixture = json.loads((Path(__file__).resolve().parents[2]
        / "docs/learner-state/p06/p06-4/fixtures/planning.json").read_text())
    exemplar = manual["manifest"]["batches"][0]["document"]["events"][0]
    count = planner_fixture["oversized"]["event_count"]
    events = [exemplar | {"event_id": uid(), "expected_revision": index} for index in range(count)]
    chunks = batches(persisted, events)
    lab.check("oversized planner preserves stable identities, original times and contiguous revisions",
              [len(chunk["document"]["events"]) for chunk in chunks] == [100, 1]
              and chunks == batches(persisted, events)
              and [event for chunk in chunks for event in chunk["document"]["events"]] == events)
    structural = prepare(scope, persisted, {
        "checkpoint": manual["checkpoint"], "owner_revision": 0, "last_observed_at": None,
        "consent_version": 0, "incomplete": False,
        "observations": [{"event": event, "committed": False, "capture_order": index, "introduction": None,
                          "last_item_observed_at": None, "reference": {"id": uid(), "event_digest": digest(event),
                                                                        "evidence_digest": digest(event)}}
                         for index, event in enumerate(events)],
    }, "manual", {"id": uid()})
    lab.check("oversized full plan remains pending for durable submission",
              structural["reason"] == "DURABLE_MANIFEST_REQUIRED" and structural["manifest"]["batches"] == chunks)
    big_events = [item | {"payload": {"bounded": "π" * 14700}} for item in events[:20]]
    lab.check("byte budget splits before 100 events and enforces individual payload size",
              [len(chunk["document"]["events"]) for chunk in batches(persisted, big_events)] == [8, 8, 4])
    try:
        batches(persisted, [exemplar | {"payload": {"bounded": "π" * 16400}}])
    except ValueError as error:
        lab.check("an individually oversized payload is withheld", str(error) == "EVENT_BOUNDS_EXCEEDED")
    else:
        raise AssertionError("oversized individual payload was accepted")
    schema_path = Path(__file__).resolve().parents[2] / "docs/learner-state/p06/p06-4/schemas/v1/authorization.schema.json"
    schema = json.loads(schema_path.read_text())
    Draft202012Validator.check_schema(schema)
    for name, document in (("manifest", closing), ("grant_receipt", grant)):
        Draft202012Validator(schema | {"$ref": f"#/$defs/{name}"},
                              registry=lab.registry.with_resource(schema["$id"], Resource.from_contents(schema))).validate(document)
    lab.check("private schema validates real manifest and grant receipts", True)
    lab.check("all canonical learning relations and prior committed rows survive consent tests", before == p05.history_hash())
    private_opening_and_dedup(b, foreign_owner, catalog, planner_fixture)

    lab.check("learner Data API and restricted logins lack direct access to grant tables and canonical writers",
              lab.rpc("request_v1", {}, a, "ielts_p064_private")[0] in (403, 404, 406)
              and sql_runtime("SAVE", "select * from ielts_p064_private.grants;").returncode != 0
              and sql_runtime("SETTINGS", "select * from learner_private.learning_events;").returncode != 0)
    lab.check("forced RLS, no-login roles and closed direct execute paths verified in catalog",
              lab.sql("""
              select bool_and(relrowsecurity and relforcerowsecurity)
                and not has_function_privilege('authenticated','ielts_p064_private.request_v1(jsonb,text,jsonb)','EXECUTE')
                and not has_function_privilege('service_role','ielts_p064_private.request_v1(jsonb,text,jsonb)','EXECUTE')
                and not exists (select from pg_roles where rolname = 'ielts_p064_authority'
                  and (rolcanlogin or rolbypassrls or rolsuper))
              from pg_class where relnamespace = 'ielts_p064_private'::regnamespace and relkind = 'r';
              """) == "t")

    logs = subprocess.run(lab.compose + ["logs", "--no-color"], capture_output=True, check=True, timeout=12).stdout
    lab.check("service logs exclude fixture credentials, bearer tokens and the private checkpoint",
              all(value.encode() not in logs for value in [*lab.sensitive, OPENING["next_action"]]))


if __name__ == "__main__":
    main()
