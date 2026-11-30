"""Run P06.3 against restricted PostgreSQL login roles and native GoTrue sessions."""
import base64
import json
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from uuid import uuid4

import p03_http as lab
import p05_http as p05
from challenge import TARGET, backend_document
from corpus import Corpus
from evidence import (
    EVIDENCE_NOTE,
    PIN,
    READING_ACTIVITY,
    READING_SLOT,
    ROOT,
    Catalog,
    Rejected,
    event_id,
    schema,
)
from ingress import Ingress
from jsonschema import Draft202012Validator
from lexical import lexical_identity
from retrieval import Reader

ROLES = {"A": "ielts_p063_lab_a", "B": "ielts_p063_lab_b"}
FUNCTIONS = {"context_v1", "evidence_v1", "attest_v1"}


def uid():
    return str(uuid4())


def claims(token):
    data = token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(data + "=" * (-len(data) % 4)))


def sql_runtime(label, statement):
    # The Docker command is a lab-only client launcher. PostgreSQL receives a restricted login.
    command = lab.compose + ["exec", "-T", "db", "sh", "-c",
                             ('IFS= read -r PGPASSWORD && export PGPASSWORD && '
                              'exec psql -h 127.0.0.1 -X -Atq -U "$1" -d postgres -v ON_ERROR_STOP=1'),
                             "sh", ROLES[label]]
    return subprocess.run(command, input=lab.config[f"P02_EVIDENCE_{label}_PASSWORD"] + "\n" + statement,
                          capture_output=True, text=True, timeout=12, check=False)


def call(label, function, params):
    assert function in FUNCTIONS
    arguments = [lab.sql_value(value) if isinstance(value, str) else str(value) for value in params[:5]]
    if function == "evidence_v1":
        arguments.append(lab.sql_value(params[5]))
    if function == "attest_v1":
        arguments.append(lab.sql_value(json.dumps(params[5], allow_nan=False)) + "::jsonb")
    query = f"select to_json(ielts_p063_private.{function}({','.join(arguments)}));\n"
    completed = sql_runtime(label, query)
    if completed.returncode:
        raise RuntimeError(completed.stderr.splitlines()[0])
    return json.loads(completed.stdout) if completed.stdout.strip() else None


def proposal(metadata, kind, payload, revision=0):
    fields = ("session_id", "source", "observed_at", "local_date", "timezone", "utc_offset_seconds")
    return {"version": "p06-3-assessment-proposal-v1", "event": {
        **{key: deepcopy(metadata[key]) for key in fields},
        "event_id": event_id(metadata["observation_id"]), "event_type": kind,
        "policy_version": "learning-policy-v1", "contract_version": 1,
        "expected_revision": revision, "payload": deepcopy(payload),
    }}


def denied(code, function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except Rejected as error:
        return error.result["code"] == code
    return False


def main():
    Draft202012Validator.check_schema(schema)
    lab.check("pinned Unicode round trip retains authored POS and sense, escapes percent and pipe",
              lexical_identity("  ＳＴＲＡẞＥ\u2003A%|B ", "noun|label", "one%") ==
              ("strasse a%|b", "strasse a%25%7Cb|noun%7Clabel|one%25"))
    a, owner_a = lab.token_for("A")
    b, owner_b = lab.token_for("B")
    installation, teaching_id, practice_id, foreign_id, assisted_id = (uid() for _ in range(5))
    for label, owner, sessions in (("A", owner_a, (teaching_id, practice_id, assisted_id)),
                                   ("B", owner_b, (foreign_id,))):
        role = ROLES[label]
        password = lab.sql_value(lab.config[f"P02_EVIDENCE_{label}_PASSWORD"])
        lab.sql(f"create role {role} login inherit nobypassrls nocreatedb nocreaterole password {password}; "
                f"grant ielts_p063_ingress to {role} with inherit true, set false;")
        for session in sessions:
            lab.sql(f"""
              insert into ielts_p063_private.contexts
              select '{role}','{installation}',learner_id,'{session}',timezone
              from learner_private.learner_profiles where learner_id='{owner}';
            """)
    lab.check("runtime connects as restricted PostgreSQL ingress login",
              sql_runtime("A", "select session_user,current_user;").stdout.strip() == f"{ROLES['A']}|{ROLES['A']}")
    catalog = Catalog()
    traces = []

    def transport(operation, filters):
        traces.append((operation, filters))
        return backend_document(operation, filters)

    def gateway(session, bearer=a, label="A", instance=installation):
        return Ingress(instance, session, bearer, lambda function, params: call(label, function, params),
                       catalog, Reader(transport), Corpus(ROOT, PIN, private_projection=True))

    before = p05.history_hash()
    teaching = gateway(teaching_id)
    start = teaching.learner_action(uid(), "open")["observation"]
    lab.check("native ingress binds owner, installation, exact study and Auth sessions with a frozen zone/date",
              (start["owner_id"], start["installation_id"], start["session_id"], start["auth_session_id"],
               start["timezone"], start["utc_offset_seconds"]) ==
              (owner_a, installation, teaching_id, claims(a)["session_id"], "Asia/Ho_Chi_Minh", 25200))
    lab.check("forged scopes fail before action creation",
              all(denied("AUTH_CONTEXT_REQUIRED", actor.learner_action, uid(), "open") for actor in
                  (gateway(teaching_id, b), gateway(teaching_id, instance=uid()), gateway(uid()))))
    lab.check("a real open observation leaves session lifecycle evidence pending",
              teaching.validate(start["observation_id"], proposal(start, "SESSION_OPENED",
                  {"skill": "vocabulary", "activity_type": "isolated", "environment": "local"})) ==
              {"status": "PENDING", "code": "ACTIVITY_OBSERVED"})
    lab.check("introductions require an actual authored-item presentation",
              denied("EVIDENCE_BINDING_MISMATCH", teaching.learner_action, uid(), "introduce"))
    presented = teaching.learner_action(uid(), "present")
    introduction = teaching.learner_action(uid(), "introduce", exercise_id=presented["exercise_id"])["observation"]
    intro_id = introduction["observation_id"]
    intro_proposal = proposal(introduction, "ITEM_INTRODUCED", catalog.introduction)
    intro_event = intro_proposal["event"]["event_id"]
    for name, value in (("sense_key", "different sense"), ("pos", "noun"), ("normalized_expression", "Ⅽram"),
                        ("kind", "pattern"), ("normalization_version", "invented-version")):
        changed = deepcopy(intro_proposal)
        changed["event"]["payload"][name] = value
        lab.check(f"rejects inconsistent authored {name}", teaching.validate(intro_id, changed)["status"] == "REJECTED")
    wrong_source = deepcopy(intro_proposal)
    wrong_source["event"]["source"]["item_id"] = "VOC-AUTH-EDU-002"
    lab.check("rejects a different source item or caller-supplied turn identity",
              teaching.validate(intro_id, wrong_source)["code"] == "EVIDENCE_BINDING_MISMATCH"
              and teaching.validate(intro_id, intro_proposal | {"turn_id": uid()})["code"] == "INVALID_PROPOSAL")
    issued = teaching.validate(intro_id, intro_proposal)
    lab.check("valid introduction attests exact event without authorizing writes",
              issued["status"] == "VALIDATED" and issued["write_authorized"] is False)
    exact_retry = teaching.validate(intro_id, intro_proposal)
    changed = deepcopy(intro_proposal)
    changed["event"]["expected_revision"] += 1
    lab.check("exact event retry returns the same reference and changed content reconciles",
              exact_retry == issued | {"status": "ALREADY_VALIDATED"}
              and teaching.validate(intro_id, changed)["code"] == "OBSERVATION_ALREADY_BOUND")
    lab.check("a valid attestation cannot authorize direct submission",
              lab.rpc("submit_learning_events", {"batch_id": uid(), "events": [intro_proposal["event"]]}, a)[1].get(
                  "code") == "SAVE_INTENT_REQUIRED")

    practice = gateway(practice_id)
    lab.check("no new adapter starts with model-authorized CLEAR state",
              practice.route({"name": "VIEW_PROGRESS", "assessment": "CLEAR"})["code"] == "INVALID_PROPOSAL"
              and practice.route({"name": "VIEW_PROGRESS"})["status"] == "ASSESSMENT_CONTEXT_REQUIRED")
    practice.learner_action(uid(), "open")
    lab.check("missing introduction and same-interaction echo cannot start independent assessment",
              denied("INTRODUCTION_REQUIRED", practice.learner_action, uid(), "begin_recall", introduction=uid())
              and denied("INTRODUCTION_REQUIRED", teaching.learner_action, uid(), "begin_recall", introduction=intro_event))
    exercise = practice.learner_action(uid(), "begin_recall", introduction=intro_event)
    exercise_id = exercise["exercise_id"]
    lab.check("trusted exercise prompt omits the target and assessment starts without reading the checkpoint",
              "cram" not in exercise["prompt"] and not traces)
    practice.learner_action(uid(), "message", text="Show my progress")
    lab.check("model proposals cannot assert CLEAR, replace the exercise or invent a submitted turn",
              practice.route({"name": "VIEW_PROGRESS", "scope": {"assessment": "CLEAR"}})["status"] == "AWAITING_RESPONSE"
              and practice.route({"name": "SUBMIT_ANSWERS", "exercise": uid()})["status"] == "REJECTED"
              and practice.validate(uid(), intro_proposal)["code"] == "OBSERVATION_REQUIRED"
              and denied("EVIDENCE_BINDING_MISMATCH", practice.learner_action, uid(), "submit", text="cram",
                         exercise_id=uid()))
    save_action = uid()
    practice.learner_action(save_action, "message", text="Save my progress")
    save = practice.route({"name": "VIEW_PROGRESS", "scope": {"session_id": teaching_id}})
    lab.check("deferred save retains its actual action without reading protected checkpoint or corpus content",
              save["status"] == "PROPOSAL_DEFERRED" and not traces
              and practice.pending_actions() == ({"action": "SAVE_PROGRESS", "session_id": practice_id,
                                                 "action_id": save_action},))
    lab.check("missing or blank actual response does not become failure",
              denied("OBSERVATION_REQUIRED", practice.learner_action, uid(), "submit", text="\u2003", exercise_id=exercise_id))

    failure_ids = []
    for response in ("cramming", "I don't know"):
        action_id = uid()
        observed = practice.learner_action(action_id, "submit", text=response, exercise_id=exercise_id)["observation"]
        lab.check("stable action retry preserves the exact capture and rejects changed response text",
                  practice.learner_action(action_id, "submit", text=response, exercise_id=exercise_id)["observation"] ==
                  observed and denied("OBSERVATION_ALREADY_BOUND", practice.learner_action, action_id, "submit",
                                      text="cram", exercise_id=exercise_id))
        lab.check("genuine actual response uses the existing R3 feedback path without a target disclosure",
                  practice.route({"name": "REQUEST_SOLUTIONS", "scope": {"item_numbers": [3]}})["status"] ==
                  "FEEDBACK_READY" and not traces)
        assessed = {"entry_key": catalog.key, "assessment_kind": "review", "outcome": "failed",
                    "assistance": "none", "new_context": False, "evidence": EVIDENCE_NOTE}
        failed = proposal(observed, "ITEM_ASSESSED", assessed)
        result = practice.validate(action_id, failed)
        lab.check("actual independently verified failure receives narrowly scoped evidence",
                  result["status"] == "VALIDATED" and result["attestation"]["scope"] == "OBJECTIVE_EXACT_FORM")
        failure_ids.append((result["attestation"]["event_id"], observed["local_date"]))
        lab.check("fabricated recall, productive and independence claims remain unverified",
                  practice.validate(action_id, proposal(observed, "ITEM_ASSESSED", assessed | {"outcome": "recalled"}))[
                      "code"] == "ASSESSMENT_CLAIM_MISMATCH"
                  and practice.validate(action_id, proposal(observed, "ITEM_ASSESSED", assessed | {"outcome": "productive",
                                                                                                "new_context": True}))[
                      "code"] == "SEMANTIC_VALIDATION_UNAVAILABLE"
                  and practice.validate(action_id, proposal(observed, "ITEM_ASSESSED", assessed | {"outcome": "productive"}))[
                      "status"] in {"REJECTED", "PENDING"}
                  and practice.validate(action_id, proposal(observed, "ITEM_ASSESSED", assessed | {"assistance": "hint"}))[
                      "status"] == "REJECTED")
        lab.check("current exercise cannot be replaced by another submission or a model move to clear",
                  denied("OBSERVATION_ALREADY_BOUND", practice.learner_action, uid(), "submit", text=response,
                         exercise_id=exercise_id)
                  and denied("EVIDENCE_BINDING_MISMATCH", practice.learner_action, uid(), "begin_recall",
                             introduction=intro_event))
        pending_before = practice.pending_actions()
        practice.learner_action(uid(), "leave", exercise_id=exercise_id)
        lab.check("intentional leave preserves deferred actions and makes no protected read",
                  practice.pending_actions() == pending_before and not traces
                  and practice.route()["status"] == "ASSESSMENT_CONTEXT_REQUIRED")
        exercise_id = practice.learner_action(uid(), "begin_recall", introduction=intro_event)["exercise_id"]

    lab.check("genuine separate same-day failures receive distinct evidence references",
              failure_ids[0][0] != failure_ids[1][0] and failure_ids[0][1] == failure_ids[1][1])
    observed = practice.learner_action(uid(), "submit", text="ＣraM", exercise_id=exercise_id)["observation"]
    actual_id = observed["observation_id"]
    success = proposal(observed, "ITEM_ASSESSED", assessed | {"outcome": "recalled"})
    lab.check("reviewed exact form is independently supported after Unicode normalization",
              practice.validate(actual_id, success)["status"] == "VALIDATED")
    practice.learner_action(uid(), "leave", exercise_id=exercise_id)
    lab.check("immediate echo after displaying or using the target is withheld",
              denied("INDEPENDENCE_UNVERIFIED", practice.learner_action, uid(), "begin_recall", introduction=intro_event))
    practice.learner_action(uid(), "message", text="Save my progress")
    safe = practice.route()
    lab.check("verified clear mode allows a new learner-requested preview but no raw page or target",
              bool(traces) and TARGET not in str(safe) and "checkpoint" not in safe and "pages" not in safe)

    helper = gateway(assisted_id)
    helper.learner_action(uid(), "open")
    hint = helper.learner_action(uid(), "hinted_recall", introduction=intro_event)
    assisted = helper.learner_action(uid(), "submit", text="cram", exercise_id=hint["exercise_id"])["observation"]
    lab.check("assisted success qualifies only as assisted",
              helper.validate(assisted["observation_id"], proposal(assisted, "ITEM_ASSESSED", assessed | {
                  "outcome": "assisted", "assistance": "hint"}))["status"] == "VALIDATED"
              and helper.validate(assisted["observation_id"], proposal(assisted, "ITEM_ASSESSED", assessed | {
                  "outcome": "recalled"}))["code"] == "ASSESSMENT_CLAIM_MISMATCH")
    helper.learner_action(uid(), "leave", exercise_id=hint["exercise_id"])
    lab.check("a previously shown hint and its cached prompt cannot start a later independent exercise",
              denied("INDEPENDENCE_UNVERIFIED", helper.learner_action, uid(), "begin_recall", introduction=intro_event))
    presentation_action = uid()
    seen = helper.learner_action(presentation_action, "present")
    encountered = helper.learner_action(uid(), "encounter", exercise_id=seen["exercise_id"],
                                      introduction=intro_event)["observation"]
    lab.check("genuine later encounter binds its exact prior introduction",
              helper.validate(encountered["observation_id"], proposal(encountered, "ITEM_REENCOUNTERED", {
                  "entry_key": catalog.key, "evidence_type": "authored-reencounter"}))["status"] == "VALIDATED")
    lab.check("retrying an acknowledged teaching action cannot replay the cached target",
              denied("EVIDENCE_BINDING_MISMATCH", helper.learner_action, presentation_action, "present"))

    connection_a = (installation, owner_a, practice_id, claims(a)["session_id"], claims(a)["exp"])
    saved = call("A", "evidence_v1", connection_a + (event_id(actual_id),))
    record = {key: value for key, value in saved.items() if key not in {"event_digest", "evidence_digest", "issued_at"}}
    rebind = deepcopy(record)
    rebind["event"]["event_id"] = uid()
    lab.check("database refuses another event ID for one stable observation",
              call("A", "attest_v1", connection_a + (rebind,)) ==
              {"status": "RECONCILE", "code": "OBSERVATION_ALREADY_BOUND"})
    stale = deepcopy(record)
    stale["introduction_event_id"] = uid()
    lab.check("database enforces exact owned introduction link",
              call("A", "attest_v1", connection_a + (stale,))["code"] == "INTRODUCTION_REQUIRED")
    with ThreadPoolExecutor(max_workers=2) as workers:
        results = list(workers.map(lambda _: call("A", "attest_v1", connection_a + (record,)), range(2)))
    lab.check("concurrent exact retries reuse original evidence and timestamp",
              results[0] == results[1] and results[0]["status"] == "ALREADY_VALIDATED"
              and saved == call("A", "evidence_v1", connection_a + (event_id(actual_id),)))
    connection_b = (installation, owner_b, foreign_id, claims(b)["session_id"], claims(b)["exp"])
    lab.check("cross-owner lookups and issuance cannot cross restricted DB bindings",
              call("B", "evidence_v1", connection_b + (intro_event,)) is None
              and call("B", "evidence_v1", connection_a + (intro_event,)) is None
              and call("B", "attest_v1", connection_b + (record,))["code"] == "EVIDENCE_BINDING_MISMATCH")
    lab.check("direct REST cannot invoke evidence issuance with learner credentials",
              lab.rpc("attest_v1", {}, a, profile="ielts_p063_private")[0] in {401, 403, 404, 406})
    lab.check("catalog verifies forced RLS, restricted function owners and zero learner privileges",
              lab.sql("""
              select bool_and(c.relrowsecurity and c.relforcerowsecurity)
                and not has_schema_privilege(
                  'authenticated',
                  'ielts_p063_private',
                  'usage')
                and not has_schema_privilege('service_role','ielts_p063_private','usage')
                and not has_table_privilege('authenticated','ielts_p063_private.attestations','SELECT,INSERT,UPDATE')
                and (select bool_and(p.prosecdef and r.rolname='ielts_p063_authority' and not r.rolcanlogin
                                     and not r.rolbypassrls and not r.rolsuper
                                     and p.proconfig = array['search_path=pg_catalog, pg_temp']
                                     and not has_function_privilege('authenticated',p.oid,'execute')
                                     and not has_function_privilege('anon',p.oid,'execute')
                                     and not has_function_privilege('service_role',p.oid,'execute'))
                     from pg_proc p join pg_roles r on r.oid=p.proowner
                     where p.pronamespace='ielts_p063_private'::regnamespace)
              from pg_class c where c.relnamespace='ielts_p063_private'::regnamespace and relkind='r';
              """) == "t")
    lab.check("the database binds scope and exact event in two reproducible digests", lab.sql("""
        select bool_and(
          event_digest = encode(sha256(convert_to((record->'event')::text, 'UTF8')), 'hex')
          and evidence_digest = encode(sha256(convert_to(record::text, 'UTF8')), 'hex'))
        from ielts_p063_private.attestations;
    """) == "t")
    lab.check("ingress cannot read/write tables directly, issue P04 synthetic evidence or escalate",
              all("permission denied" in sql_runtime("A", stmt).stderr for stmt in (
                  "select * from ielts_p063_private.attestations;",
                  "insert into ielts_p063_private.attestations default values;",
                  "update ielts_p063_private.attestations set record='{}';",
                  "select * from ielts_p04_private.p04_observations;",
                  "set role ielts_p063_authority;",
              )))
    expired = lab.rewrite_claims(a, exp=int(time.time()) - 1)
    lab.check("expired signed credentials and expired DB context are rejected",
              denied("AUTH_CONTEXT_REQUIRED", gateway, practice_id, expired)
              and call("A", "context_v1", connection_a[:4] + (1,)) is None)

    reading = practice.learner_action(uid(), "begin_reading")
    reading_id = uid()
    reading_obs = practice.learner_action(reading_id, "submit", exercise_id=reading["exercise_id"],
                                          text="FALSE")["observation"]
    attempt = {"attempt_id": reading_id, "skill": "reading", "scope": READING_ACTIVITY,
               "attempt_type": "unseen", "evidence_medium": "text", "assessment_status": "qualitative",
               "items": [{"item_id": READING_SLOT, "verification": "unverified", "outcome": "observed"}]}
    reading_feedback = practice.route()
    lab.check("actual authored Reading slot preserves R3 qualitative feedback and combined-key withholding",
              reading_feedback["status"] == "FEEDBACK_READY" and reading_feedback["grading"] == "qualitative"
              and reading_feedback["verified_accuracy"] is None and "reference_keys" not in reading_feedback)
    lab.check("genuine attempt remains pending for unresolved exposure and unsupported grading",
              practice.validate(reading_id, proposal(reading_obs, "ATTEMPT_RECORDED", attempt))[
                  "code"] == "EXPOSURE_UNRESOLVED"
              and practice.validate(reading_id, proposal(reading_obs, "ATTEMPT_RECORDED",
                  attempt | {"correct": 1, "total": 1, "assessment_status": "verified"}))[
                      "code"] == "SEMANTIC_VALIDATION_UNAVAILABLE")
    error = {"error_id": uid(), "group_id": uid(), "error_signature": "fixture", "signature_version": "fixture",
             "skill": "vocabulary", "category": "fixture", "observed_evidence": EVIDENCE_NOTE}
    occurrence = next(row for row, _ in practice._captures.values() if row.get("response") == "cramming")
    mismatch = occurrence["observation"]
    lab.check("objective mismatch stays pending and cannot prove cause, correction, or error resolution",
              practice.validate(mismatch["observation_id"], proposal(mismatch, "ERROR_OBSERVED", error))[
                  "code"] == "MISMATCH_OBSERVED"
              and practice.validate(mismatch["observation_id"], proposal(mismatch, "ERROR_OBSERVED", error | {
                  "verified_cause": "invented cause", "cause_evidence": "model opinion"}))[
                      "code"] == "SEMANTIC_VALIDATION_UNAVAILABLE")
    practice.learner_action(uid(), "leave", exercise_id=reading["exercise_id"])
    activity = practice.learner_action(uid(), "activity")["observation"]
    unit_progress = {"track_id": "EVU-ADV", "unit_key": "EVU-ADV-U001", "status": "partial"}
    lab.check("actual scoped curriculum activity remains pending without meeting completion requirements",
              practice.validate(activity["observation_id"], proposal(activity, "UNIT_PROGRESS_UPDATED", unit_progress)) ==
              {"status": "PENDING", "code": "ACTIVITY_OBSERVED"})
    lab.check("activity evidence cannot infer curriculum completion or change standing consent",
              practice.validate(activity["observation_id"], proposal(activity, "UNIT_PROGRESS_UPDATED",
                  unit_progress | {"status": "completed", "evidence_item_ids": ["VOC-AUTH-EDU-001"]}))[
                      "code"] == "EVENT_UNSUPPORTED"
              and practice.validate(activity["observation_id"], proposal(activity, "CONSENT_CHANGED",
                  {"save_consent": True}))["code"] == "EVENT_UNSUPPORTED"
              and practice.validate(activity["observation_id"], proposal(activity, "SESSION_CLOSED",
                  {"current_item": None}))["code"] == "EVENT_UNSUPPORTED"
              and practice.validate(mismatch["observation_id"], proposal(mismatch, "ERROR_RETESTED",
                  {"group_id": uid(), "result": "passed", "independent": True, "new_context": True,
                   "evidence": "model assertion"}))["code"] == "EVENT_UNSUPPORTED")
    lab.check("evidence leaves all 18 authoritative learning relations unchanged", p05.history_hash() == before)
    lab.check("attestation persistence includes no raw response body or transcript",
              lab.sql("select count(*) from ielts_p063_private.attestations") == "6"
              and lab.sql("""select bool_and(not (record->'observation' ? 'response'))
                           from ielts_p063_private.attestations""") == "t")
    logout, _ = lab.request(lab.auth_url + "/logout", {}, a)
    lab.check("native revocation invalidates the live trusted context and evidence access",
              logout == 204 and practice.route()["code"] == "AUTH_CONTEXT_REQUIRED"
              and call("A", "evidence_v1", connection_a + (event_id(actual_id),)) is None)
    logs = subprocess.run(lab.compose + ["logs", "--no-color"], capture_output=True, check=True, timeout=12).stdout
    lab.check("Auth, DB and REST logs exclude fixture credentials, target canary and transcripts",
              all(value.encode() not in logs for value in [*lab.sensitive, TARGET, "I don't know"]))


if __name__ == "__main__":
    main()
