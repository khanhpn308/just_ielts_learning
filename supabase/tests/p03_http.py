"""Exercise the authenticated P03 RPC and its PostgreSQL transaction on an isolated lab."""
import base64
import hashlib
import hmac
import json
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Event
from zoneinfo import ZoneInfo

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

env_file, auth_url, rest_url, foreign_env, foreign_auth_url, *compose = sys.argv[1:]
config = dict(line.split("=", 1) for line in Path(env_file).read_text().splitlines())
docs = Path(__file__).resolve().parents[2] / "docs/learner-state"
schemas = {
    path.stem.split(".")[0]: json.loads(path.read_text())
    for path in [*(docs / "p01/schemas/v1").glob("*.json"), *(docs / "p03/schemas/v1").glob("*.json")]
}
registry = Registry().with_resources((s["$id"], Resource.from_contents(s)) for s in schemas.values())
validators = {
    name: Draft202012Validator(schemas[name], registry=registry, format_checker=FormatChecker())
    for name in ("submit", "batch-response", "receipt")
}
for name in validators:
    Draft202012Validator.check_schema(schemas[name])

opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
psql = compose + ["exec", "-T", "db", "psql", "-h", "127.0.0.1", "-X", "-Atq",
                  "-U", "postgres", "-d", "postgres", "-v", "ON_ERROR_STOP=1"]
sensitive = list(config.values())


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("PASS", label, flush=True)


def request(url, value, token=None, headers=None):
    body = value if isinstance(value, bytes) else json.dumps(value, allow_nan=False).encode()
    headers = {"Content-Type": "application/json"} | (headers or {})
    if token:
        headers["Authorization"] = "Bearer " + token
    try:
        response = opener.open(urllib.request.Request(url, body, headers), timeout=8)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        raw = response.read(196609)
        assert len(raw) <= 196608
        return response.status, json.loads(raw) if raw else None


def rpc(name, value, token=None, profile="ielts_p03_api"):
    return request(rest_url + "/rpc/" + name, value, token, {"Content-Profile": profile})


def sql(statement):
    result = subprocess.run(psql, input=statement, text=True, capture_output=True, check=True, timeout=10)
    return result.stdout.strip()


def sql_value(value):
    return "'" + value.replace("'", "''") + "'"


def token_for(learner, issuer=auth_url, credentials=config, installation="local"):
    status, body = request(issuer + "/token?grant_type=password", {
        "email": f"p02-{learner.lower()}@example.invalid",
        "password": credentials[f"P02_LEARNER_{learner}_PASSWORD"],
    })
    check(f"{installation} GoTrue authenticates learner {learner}", status == 200)
    sensitive.extend([body["access_token"], body["refresh_token"]])
    return body["access_token"], body["user"]["id"]


def b64(raw):
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def rewrite_claims(token, **replacements):
    header, data, _ = token.split(".")
    claims = json.loads(base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))) | replacements
    content = header + "." + b64(json.dumps(claims).encode())
    signature = hmac.digest(config["P02_JWT_SECRET"].encode(), content.encode(), hashlib.sha256)
    changed = content + "." + b64(signature)
    sensitive.append(changed)
    return changed


def approve(owner, batch, *, revoked=False, expired=False, consent=None):
    # This is the lab operator. Exercise schema validation before attesting the exact observed batch.
    validators["submit"].validate(batch)
    events = sql_value(json.dumps(batch["events"], ensure_ascii=True))
    version = "p.consent_version" if consent is None else str(consent)
    expiry = "-" if expired else "+"
    sql(f"""
      insert into ielts_p03_private.synthetic_save_intents
        (learner_id,batch_id,approved_events,consent_version,expires_at,revoked)
      select p.learner_id,'{batch['batch_id']}',{events}::jsonb,{version},
        now() {expiry} interval '1 minute',{str(revoked).lower()}
      from learner_private.learner_profiles p where p.learner_id = '{owner}';
    """)


def submit(batch, token, expected, code=None):
    status, body = rpc("submit_learning_events", batch, token)
    observed = (status, body.get("status"), body.get("code"))
    assert status == 200 and body.get("status") == expected, observed
    if code is not None:
        assert body.get("code") == code, observed
    validators["batch-response"].validate(body)
    for receipt in body.get("receipts", []):
        validators["receipt"].validate(receipt)
    return body


def state(owner):
    return sql(f"""
      select p.revision || ':' || count(e.event_id) || ':' || coalesce(max(e.commit_sequence),0)
      from learner_private.learner_profiles p
      left join learner_private.learning_events e using (learner_id)
      where p.learner_id = '{owner}' group by p.revision;
    """)


@contextmanager
def profile_lock(owner):
    with subprocess.Popen(psql, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, text=True, bufsize=1) as connection:
        connection.stdin.write(f"begin; select 1 from learner_private.learner_profiles "
                               f"where learner_id = '{owner}' for update;\n")
        connection.stdin.flush()
        assert connection.stdout.readline().strip() == "1"
        try:
            yield connection
        finally:
            if not connection.stdin.closed:
                connection.stdin.write("rollback;\n")
                connection.stdin.close()


counter = 0
fixture_time = datetime(2026, 1, 15, 16, 59, tzinfo=timezone.utc)
source = {"ref_kind": "user_material", "user_material_id": "P03-UNIT-FIXTURE",
          "verification": "provisional", "evidence_locator": "fixture/worksheet"}
source_two = {"ref_kind": "user_material", "user_material_id": "P03-REVIEW-FIXTURE",
              "verification": "unverified", "evidence_locator": "fixture/review"}
zone_a, zone_b = "Asia/Ho_Chi_Minh", "Pacific/Auckland"
session_a = str(uuid.uuid4())
session_b = str(uuid.uuid4())


def uid():
    global counter
    counter += 1
    return f"a0300000-0000-4000-8000-{counter:012}"


def event(kind, revision, payload, time_offset=0, zone=zone_a, **extra):
    observed = fixture_time + timedelta(seconds=time_offset)
    local = observed.astimezone(ZoneInfo(zone))
    return {"event_id": uid(), "event_type": kind, "expected_revision": revision, "contract_version": 1,
            "policy_version": "p03-synthetic-v1", "observed_at": observed.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "local_date": local.date().isoformat(), "timezone": zone,
            "utc_offset_seconds": int(local.utcoffset().total_seconds()), "payload": payload} | extra


def batch(*events):
    return {"batch_id": uid(), "events": list(events)}


def track(revision, offset=0, zone=zone_a, track_id="P03-TRACK"):
    return event("TRACK_SELECTED", revision, {"track_id": track_id}, offset, zone)


def lifecycle(kind, revision, seconds, payload, session=session_a, zone=zone_a):
    return event("SESSION_" + kind, revision, payload, seconds, zone, session_id=session)


def get_receipt(event_id, token):
    return rpc("get_event_receipt", {"requested_event_id": event_id}, token)


def allowed(owner, token, candidate, status="COMMITTED", code=None):
    approve(owner, candidate)
    return submit(candidate, token, status, code)


def main():
    a, owner_a = token_for("A")
    b, owner_b = token_for("B")
    foreign_config = dict(line.split("=", 1) for line in Path(foreign_env).read_text().splitlines())
    foreign_token, foreign_owner = token_for("A", foreign_auth_url, foreign_config, "foreign installation")
    initial = batch(track(0))
    for _ in range(30):
        try:
            if rpc("get_my_profile", {}, a, "ielts_p02_api")[0] == 200:
                break
        except (OSError, ValueError):
            pass
        time.sleep(0.2)
    check("existing P02 profile is readable with the original shape",
          rpc("get_my_profile", {}, a, "ielts_p02_api") ==
          (200, {"revision": 0, "target_band": None, "timezone": zone_a}))
    check("P02 read schema has no P03 submission operation",
          rpc("submit_learning_events", initial, a, "ielts_p02_api")[0] == 404)
    check("anonymous direct submission denied", rpc("submit_learning_events", initial)[0] in (401, 403, 404))
    for label, token in [
        ("invalid JWT signature", a.rsplit(".", 1)[0] + "." + b64(bytes(32))),
        ("expired JWT", rewrite_claims(a, exp=int(time.time()) - 120)),
        ("wrong JWT issuer", rewrite_claims(a, iss="http://other.invalid")),
        ("nonexistent Auth session", rewrite_claims(a, session_id=uid())),
        ("mismatched owner and session", rewrite_claims(a, sub=owner_b)),
        ("OAuth client claim", rewrite_claims(a, client_id=uid())),
    ]:
        check(f"{label} denied", rpc("submit_learning_events", initial, token)[0] in (401, 403))
    check("actual credentials from another installation cannot submit or read receipts",
          foreign_owner != owner_a
          and rpc("submit_learning_events", initial, foreign_token)[0] in (401, 403)
          and get_receipt(initial["events"][0]["event_id"], foreign_token)[0] in (401, 403))
    check("unapproved direct RPC denied",
          submit(initial, a, "REJECTED", "SAVE_INTENT_REQUIRED").get("receipts") is None)
    approve(owner_a, initial)
    check("another learner cannot use owner A's exact intent",
          submit(initial, b, "REJECTED", "SAVE_INTENT_REQUIRED")["batch_id"] == initial["batch_id"])
    sql(f"update ielts_p03_private.synthetic_permissions set can_write = false where learner_id = '{owner_a}';")
    check("missing write permission independently denied",
          rpc("submit_learning_events", initial, a)[0] == 403)
    sql(f"update ielts_p03_private.synthetic_permissions set can_write = true where learner_id = '{owner_a}';")

    init_json = json.dumps(initial).encode()
    for label, raw in [
        ("top-level duplicate key", init_json.replace(b'"batch_id"', b'"events": [], "batch_id"', 1)),
        ("nested duplicate key", init_json.replace(b'"track_id"', b'"track_id": "other", "track_id"', 1)),
        ("unknown owner field", init_json.replace(b'"payload"', b'"learner_id": null, "payload"', 1)),
        ("invalid UTF-8", init_json.replace(b"P03-TRACK", b"\xff")),
        ("oversize ingress", init_json + b" " * 262144),
        ("excess nesting", init_json.replace(b'"P03-TRACK"', b"[" * 20 + b"null" + b"]" * 20, 1)),
    ]:
        http, body = rpc("submit_learning_events", raw, a)
        check(f"{label} denied", http >= 400 or body.get("status") == "REJECTED")
    oversized = batch(*(track(0) for _ in range(101)))
    check("batch count capped", submit(oversized, a, "REJECTED", "INVALID_REQUEST")["batch_id"] == oversized["batch_id"])
    check("failed ingress leaves the owner stream empty", state(owner_a) == "0:0:0")

    response_committed = Event()
    release_response = Event()

    def delayed_response():
        try:
            submit(initial, a, "COMMITTED")
        finally:
            response_committed.set()
        # Model a response lost after the independently committed real REST request.
        release_response.wait(5)

    with ThreadPoolExecutor(max_workers=1) as pool:
        lost = pool.submit(delayed_response)
        try:
            assert response_committed.wait(5)
            try:
                lost.result(timeout=0.02)
            except TimeoutError:
                status, saved = get_receipt(initial["events"][0]["event_id"], a)
            else:
                raise AssertionError("expected response timeout")
        finally:
            release_response.set()
    lost.result()
    policy = saved.pop("policy_version")
    r = saved
    validators["receipt"].validate(r)
    check("single-event commit and contiguous revision", state(owner_a) == "1:1:1")
    check("response timeout after commit is resolved through independent receipt lookup",
          status == 200 and policy == "p03-synthetic-v1" and r["batch_id"] == initial["batch_id"])
    check("cross-owner receipt is indistinguishable from a missing receipt",
          get_receipt(r["event_id"], b) == get_receipt(uid(), b) == (200, None))
    check("identical single-event retry returns the original receipt metadata",
          submit(initial, a, "ALREADY_COMMITTED")["receipts"] == [r | {"status": "ALREADY_COMMITTED"}])
    changed = deepcopy(initial)
    changed["events"][0]["payload"]["track_id"] = "P03-OTHER"
    check("same event and batch with different payload conflicts",
          submit(changed, a, "CONFLICT", "BATCH_MISMATCH")["current_revision"] == 1)
    check("cross-batch event reuse conflicts",
          submit(batch(initial["events"][0]), a, "CONFLICT", "EVENT_ALREADY_USED")["current_revision"] == 1)

    open_payload = {"skill": "mixed", "activity_type": "worksheet", "environment": "synthetic",
                    "track_id": "P03-TRACK", "unit_key": "P03-UNIT",
                    "current_item": "Q1", "next_action": "Try Q1"}
    pair = batch(lifecycle("OPENED", 1, 0, open_payload) | {"source": source},
                 lifecycle("PAUSED", 2, 60, {"current_item": "Q2", "duration_seconds": 15,
                                              "attempted_scope": "Q1 attempted", "next_action": "Try Q2"}))
    pair_result = allowed(owner_a, a, pair)
    check("two-event batch crosses learner-local midnight atomically",
          pair_result["committed_revision"] == 3 and state(owner_a) == "3:3:3" and sql(f"""
            select string_agg(local_date::text, ',' order by commit_sequence) from learner_private.learning_events
            where learner_id = '{owner_a}' and batch_id = '{pair["batch_id"]}';
          """) == "2026-01-15,2026-01-16")
    check("two-event exact retry has unchanged ordered receipts",
          submit(pair, a, "ALREADY_COMMITTED")["receipts"] ==
          [receipt | {"status": "ALREADY_COMMITTED"} for receipt in pair_result["receipts"]])
    check("reordered batch conflicts",
          submit(pair | {"events": pair["events"][::-1]}, a, "CONFLICT", "BATCH_MISMATCH")["current_revision"] == 3)
    changed = deepcopy(pair)
    changed["events"][0]["source"]["verification"] = "verified"
    check("changed immutable source conflicts", submit(changed, a, "CONFLICT", "BATCH_MISMATCH")["current_revision"] == 3)
    changed = deepcopy(pair)
    changed["events"][0]["observed_at"] = "2026-01-15T16:59:01Z"
    check("changed immutable observation time conflicts", submit(changed, a, "CONFLICT", "BATCH_MISMATCH")["current_revision"] == 3)
    sql(f"""
      update learner_private.learner_profiles set consent_version = 1 where learner_id = '{owner_a}';
      update ielts_p03_private.synthetic_save_intents set revoked = true where batch_id = '{pair["batch_id"]}';
    """)
    check("prior receipts remain recoverable after consent changes",
          submit(pair, a, "ALREADY_COMMITTED")["committed_revision"] == 3)
    sql(f"update ielts_p03_private.synthetic_permissions set can_read_receipts = false where learner_id = '{owner_a}';")
    check("current read authorization required even for an exact committed retry",
          rpc("submit_learning_events", pair, a)[0] == get_receipt(r["event_id"], a)[0] == 403)
    sql(f"update ielts_p03_private.synthetic_permissions set can_read_receipts = true where learner_id = '{owner_a}';")
    for options in ({"revoked": True}, {"expired": True}, {"consent": 0}):
        denied = batch(track(3, 60))
        approve(owner_a, denied, **options)
        submit(denied, a, "REJECTED", "SAVE_INTENT_REQUIRED")
    check("revoked, expired and superseded intent all denied", state(owner_a) == "3:3:3")

    failed = batch(track(3, 60, track_id="ROLLBACK-TRACK"),
                   lifecycle("PAUSED", 4, 61, {"current_item": "Q2"}))
    allowed(owner_a, a, failed, "REJECTED", "INVALID_SESSION_TRANSITION")
    check("invalid second event rolls back the ledger, batch, revision and first projection",
          state(owner_a) == "3:3:3" and get_receipt(failed["events"][0]["event_id"], a) == (200, None)
          and sql("select count(*) from learner_private.track_state where track_id = 'ROLLBACK-TRACK';") == "0"
          and sql(f"select count(*) from learner_private.submission_batches where batch_id = '{failed['batch_id']}';") == "0")
    repeated = batch(track(3, 60))
    repeated["events"] *= 2
    submit(repeated, a, "REJECTED", "DUPLICATE_EVENT_ID")
    allowed(owner_a, a, batch(track(3, 60), track(5, 61)), "CONFLICT", "NONCONSECUTIVE_REVISION")
    check("duplicate events and nonconsecutive expected revisions leave no effects", state(owner_a) == "3:3:3")

    for deferred in (False, True):
        fixture_failure = batch(track(3, 60), track(4, 60, track_id="BLOCKED-TRACK"))
        approve(owner_a, fixture_failure)
        if deferred:
            trigger = """
              create function ielts_p03_private.test_failure() returns trigger language plpgsql as $$
              begin
                if new.payload->>'track_id' = 'BLOCKED-TRACK' then
                  raise exception 'synthetic deferred FK failure' using errcode = '23503';
                end if;
                return new;
              end $$;
              create constraint trigger test_failure after insert on learner_private.learning_events
              deferrable initially deferred for each row execute function ielts_p03_private.test_failure();
            """
            relation = "learning_events"
        else:
            trigger = """
              create function ielts_p03_private.test_failure() returns trigger language plpgsql as $$
              begin
                if new.track_id = 'BLOCKED-TRACK' then raise exception 'synthetic projection failure'; end if;
                return new;
              end $$;
              create trigger test_failure before insert on learner_private.track_state
              for each row execute function ielts_p03_private.test_failure();
            """
            relation = "track_state"
        sql(trigger)
        try:
            submit(fixture_failure, a, "REJECTED", "REFERENCE_NOT_AVAILABLE" if deferred else "TRANSACTION_FAILED")
            check(f"{'deferred constraint' if deferred else 'projector'} failure leaves no receipt or revision",
                  state(owner_a) == "3:3:3" and get_receipt(fixture_failure["events"][0]["event_id"], a) == (200, None))
        finally:
            sql(f"drop trigger test_failure on learner_private.{relation}; drop function ielts_p03_private.test_failure();")

    status, candidates = rpc("get_my_sessions", {}, a)
    check("paused exact checkpoint is available",
          status == 200 and candidates[0]["current_item"] == "Q2" and candidates[0]["can_resume"]
          and candidates[0]["attempted_scope"] == "Q1 attempted" and candidates[0]["duration_seconds"] == 15)
    allowed(owner_a, a, batch(lifecycle("RESUMED", 3, 61, {})))
    allowed(owner_a, a, batch(lifecycle("OPENED", 4, 62, open_payload, session_b) | {"source": source}))
    status, candidates = rpc("get_my_sessions", {}, a)
    check("multiple sessions are explicit and bounded",
          status == 200 and {s["session_id"] for s in candidates} == {session_a, session_b}
          and rpc("get_my_sessions", {"requested_session_id": session_a}, b) == (200, []))
    allowed(owner_a, a, batch(lifecycle("CLOSED", 5, 20, {"current_item": "Q2"})),
            "CONFLICT", "STALE_SESSION_OBSERVATION")

    item = {"entry_key": "bank|noun|river", "expression": "Bank", "normalized_expression": "bank",
            "normalization_version": "p03-synthetic-ascii-v1", "pos": "noun", "sense_key": "river",
            "kind": "vocabulary", "schedule_requested": False}
    allowed(owner_a, a, batch(event("ITEM_INTRODUCED", 5, item, 63, source=source, session_id=session_a)))
    allowed(owner_a, a, batch(event("ITEM_REENCOUNTERED", 6, {"entry_key": item["entry_key"],
            "evidence_type": "practice"}, 64, source=source_two, session_id=session_b)))
    stale_item = batch(event("ITEM_REENCOUNTERED", 7, {"entry_key": item["entry_key"],
                             "evidence_type": "practice"}, 63, source=source_two, session_id=session_a))
    allowed(owner_a, a, stale_item, "CONFLICT", "STALE_ITEM_OBSERVATION")
    check("new vocabulary membership and repeated encounters are distinct by session",
          sql(f"""
           select (select count(*) from learner_private.learning_items where first_session_id = '{session_a}')
           || ':' || (select count(*) from learner_private.learning_items where first_session_id = '{session_b}')
           || ':' || (select count(*) from learner_private.learning_events
                      where session_id = '{session_b}' and event_type = 'ITEM_REENCOUNTERED')
           || ':' || (select count(*) from learner_private.item_sources);
          """) == "1:0:1:2")
    allowed(owner_a, a, batch(event("ITEM_INTRODUCED", 7, item | {"entry_key": "river|noun|water", "expression": "River",
            "normalized_expression": "river", "sense_key": "water", "schedule_requested": True},
            65, source=source, session_id=session_a)), "REJECTED", "P04_REDUCER_REQUIRED")
    unsupported = [
        ("ITEM_ASSESSED", {"entry_key": item["entry_key"], "outcome": "recalled", "assistance": "none",
                          "new_context": False, "assessment_kind": "review", "evidence": "Synthetic"}, {}),
        ("ERROR_RETESTED", {"group_id": uid(), "result": "passed", "independent": True,
                           "new_context": True, "evidence": "Synthetic"}, {}),
        ("CONSENT_CHANGED", {"save_consent": True}, {}),
        ("LEGACY_BASELINE_IMPORTED", {"record_kind": "track", "record_locator": "fixture",
          "record_hash": "a" * 64, "snapshot": {"track_id": "P03-TRACK"}}, {"import_id": uid()}),
        ("CORRECTION_APPLIED", {"reason": "synthetic", "action": "void"}, {"correction_of_event_id": r["event_id"]}),
    ]
    for kind, payload, fields in unsupported:
        allowed(owner_a, a, batch(event(kind, 7, payload, 65, source=source,
                                         session_id=session_a, **fields)), "REJECTED",
                "P04_REDUCER_REQUIRED" if kind == "ITEM_ASSESSED" else "MANDATORY_PROJECTOR_UNAVAILABLE")
    check("all five unsupported event types and scheduling fail closed", state(owner_a) == "7:7:7")

    attempt_id = uid()
    attempt_payload = {"attempt_id": attempt_id, "skill": "reading", "scope": "P03-SCOPE",
                       "attempt_type": "unseen", "evidence_medium": "text", "assessment_status": "qualitative",
                       "items": [{"item_id": q, "response_excerpt": f"P03-EVIDENCE-CANARY-{q}",
                                  "verification": "provisional", "outcome": "observed"} for q in ("Q1", "Q2")]}
    def attempt(revision, offset, payload):
        return event("ATTEMPT_RECORDED", revision, payload, offset, source=source, session_id=session_a)

    unit_payload = {"track_id": "P03-TRACK", "unit_key": "P03-UNIT", "status": "completed",
                    "evidence_item_ids": ["Q1", "Q2"], "current_unit_key": "P03-UNIT"}
    def unit(revision, offset, payload=unit_payload):
        return event("UNIT_PROGRESS_UPDATED", revision, payload, offset, source=source, session_id=session_a)

    allowed(owner_a, a, batch(unit(7, 64)), "REJECTED", "COMPLETION_EVIDENCE_REQUIRED")
    hypothetical = batch(attempt(7, 64, attempt_payload))
    submit(hypothetical, a, "REJECTED", "SAVE_INTENT_REQUIRED")
    missing_evidence = batch(attempt(7, 64, attempt_payload | {
        "items": [{"item_id": "Q1", "verification": "unverified", "outcome": "observed"}]}))
    allowed(owner_a, a, missing_evidence, "REJECTED", "UNSUPPORTED_ATTEMPT_ITEM")
    allowed(owner_a, a, batch(attempt(7, 64, attempt_payload | {
        "assessment_status": "verified", "correct": 2, "total": 2})), "REJECTED", "UNSUPPORTED_ASSESSMENT")
    mismatch = batch(attempt(7, 64, attempt_payload) | {"source": source | {"evidence_locator": "does/not/exist"}})
    allowed(owner_a, a, mismatch, "REJECTED", "SOURCE_NOT_VERIFIED")
    check("hypothetical, absent, forged and unsupported scored evidence do not mutate progress",
          state(owner_a) == "7:7:7")
    allowed(owner_a, a, batch(attempt(7, 64, attempt_payload), unit(8, 65)))
    allowed(owner_a, a, batch(attempt(9, 66, attempt_payload | {"attempt_id": uid(), "attempt_type": "repeat"})))
    topic = event("TOPIC_PROGRESS_UPDATED", 10, {"topic_id": "P03-TOPIC", "status": "partial"},
                  67, source=source, session_id=session_a)
    allowed(owner_a, a, batch(topic))
    check("unseen and repeat attempts retain distinct identity and unverified metrics stay empty",
          sql("""select count(*) || ':' || count(distinct attempt_type) || ':' || count(correct)
                  || ':' || count(*) filter (where assessment_status = 'verified')
                 from learner_private.practice_attempts;""") == "2:2:0:0")
    check("evidence-backed unit completion persists and topic never advances its track",
          sql("""select u.status::text || ':' || t.status::text || ':' || s.revision
                 from learner_private.unit_progress u join learner_private.topic_progress t using (learner_id)
                 join learner_private.track_state s using (learner_id,track_id);""") == "completed:partial:9")

    group_id = uid()
    error_payload = {"group_id": group_id, "error_signature": "reading:scope",
                     "signature_version": "p03-synthetic-category-v1", "skill": "reading", "category": "scope",
                     "observed_evidence": "Synthetic mismatch", "suspected_cause": "Possible scope issue",
                     "attempt_id": attempt_id, "attempt_item_id": "Q1"}
    for revision in (11, 12):
        allowed(owner_a, a, batch(event("ERROR_OBSERVED", revision, error_payload | {"error_id": uid()},
                                        68 + revision, session_id=session_a)))
    check("two error occurrences retain one open group and an unverified cause",
          sql("""select g.status || ':' || count(*) || ':' || count(o.verified_cause)
                 from learner_private.error_groups g join learner_private.error_occurrences o
                   using (learner_id,group_id) group by g.status;""") == "open:2:0")
    allowed(owner_a, a, batch(lifecycle("CLOSED", 13, 100, {"current_item": None}, session_b)),
            "REJECTED", "INVALID_SESSION_CHECKPOINT")
    check("closing alone cannot discard a known unanswered item", state(owner_a) == "13:13:13")
    close = batch(lifecycle("CLOSED", 13, 100, {"current_item": "Q2", "duration_seconds": 35,
                                              "next_action": "Deferred by learner. Continue Q2."}))
    allowed(owner_a, a, close)
    checkpoint = rpc("get_my_sessions", {"requested_session_id": session_a}, a)[1][0]
    check("closed explicit deferral preserves the exact unfinished checkpoint",
          (checkpoint["status"], checkpoint["current_item"], checkpoint["can_resume"],
           checkpoint["attempted_scope"], checkpoint["duration_seconds"], checkpoint["revision"]) ==
          ("closed", "Q2", False, "Q1 attempted", 35, 14))
    allowed(owner_a, a, batch(lifecycle("RESUMED", 14, 101, {})), "REJECTED", "INVALID_SESSION_TRANSITION")

    for change in ({"utc_offset_seconds": 0}, {"timezone": "Invented/Zone"}, {"local_date": "2026-01-17"},
                   {"observed_at": "2099-01-01T00:00:00Z", "local_date": "2099-01-01"}):
        allowed(owner_a, a, batch(track(14, 105) | change), "REJECTED", "INVALID_OBSERVATION_TIME")
    check("wrong offset, unknown zone, inconsistent date and future observation fail closed", state(owner_a) == "14:14:14")

    # Hold a real row lock until PostgreSQL reports that both REST requests are waiting.
    first, second = batch(track(14, 110, track_id="RACE-A")), batch(track(14, 110, track_id="RACE-B"))
    approve(owner_a, first)
    approve(owner_a, second)
    wait_count = """select count(*) from pg_stat_activity where usename = 'authenticator'
                    and wait_event_type = 'Lock' and query like '%submit_learning_events%';"""
    with ThreadPoolExecutor(max_workers=2) as pool, profile_lock(owner_a):
        racing = [pool.submit(rpc, "submit_learning_events", candidate, a) for candidate in (first, second)]
        deadline = time.monotonic() + 0.6
        waiting = sql(wait_count)
        while waiting != "2" and time.monotonic() < deadline:
            time.sleep(0.01)
            waiting = sql(wait_count)
        check("two authenticated writers wait on the same learner row", waiting == "2")
        # Exiting the lock context releases both contenders before awaiting results.
    results = [job.result() for job in racing]
    statuses = sorted((http, body["status"], body.get("code") or "") for http, body in results)
    check("same-revision race commits exactly once with an explicit stale conflict",
          statuses == [(200, "COMMITTED", ""), (200, "CONFLICT", "STALE_REVISION")] and state(owner_a) == "15:15:15")

    retry = batch(track(15, 111))
    approve(owner_a, retry)
    b_batch = batch(track(0, 25259, zone_b), track(1, 25260, zone_b))
    approve(owner_b, b_batch)
    with profile_lock(owner_a):
        start = time.perf_counter()
        submit(retry, a, "CONFLICT", "RETRY_TRANSACTION")
        lock_ms = 1000 * (time.perf_counter() - start)
        check("lock timeout produces a retryable conflict with no mutation", state(owner_a) == "15:15:15")
        submit(b_batch, b, "COMMITTED")
        check("learner B writes while learner A has an exclusive revision lock", state(owner_b) == "2:2:2")
    submit(retry, a, "COMMITTED")
    check("same IDs safely commit after lock recovery", state(owner_a) == "16:16:16")
    check("New Zealand learner crosses UTC midnight with unchanged learner-local date and frozen offset",
          sql(f"""select string_agg(local_date::text || '/' || utc_offset_seconds, ',' order by commit_sequence)
                   from learner_private.learning_events where learner_id = '{owner_b}';""")
          == "2026-01-16/46800,2026-01-16/46800")

    check("ordinary runtime cannot access any P03 private relation over REST",
          request(rest_url + "/synthetic_save_intents", {}, a, {"Content-Profile": "ielts_p03_private"})[0] >= 400)
    check("ordinary runtime and legacy worker cannot update or delete the canonical ledger",
          sql("""select not has_table_privilege('authenticated','learner_private.learning_events','insert,update,delete')
                and not has_table_privilege('ielts_p03_writer','learner_private.learning_events','update,delete')
                and not has_table_privilege('ielts_learner_worker','learner_private.learning_events','update,delete')
                and not has_schema_privilege('authenticated','learner_private','usage,create')
                and not has_schema_privilege('authenticated','ielts_p03_api','create')
                and not has_function_privilege('authenticated',
                     'ielts_p03_private.project_v1(learner_private.learning_events)','execute')
                and not pg_has_role('authenticated','ielts_p03_writer','member')
                and not rolbypassrls and not rolsuper and not rolcanlogin and not rolcreaterole
                from pg_roles where rolname = 'ielts_p03_writer';""") == "t")
    check("all P03 personal tables and P01 personal tables have forced RLS",
          sql("""select count(*) from pg_class
                where relnamespace in ('learner_private'::regnamespace,'ielts_p03_private'::regnamespace)
                    and relrowsecurity and relforcerowsecurity;""") == "21")
    sql_admin = psql.copy()
    sql_admin[psql.index("-U") + 1] = "supabase_admin"
    identity = subprocess.run(sql_admin, input="set role authenticated; select current_user;", text=True,
                              capture_output=True, check=True, timeout=10)
    check("direct SQL privilege checks run as the genuine restricted role", identity.stdout.strip() == "authenticated")
    for statement in ("insert into learner_private.submission_batches default values",
                      "create table ielts_p03_api.no_ddl (id int)", "alter role authenticated bypassrls"):
        denial = subprocess.run(sql_admin, input=f"\\set VERBOSITY verbose\nset role authenticated; {statement};",
                                text=True, capture_output=True, check=False, timeout=10)
        check("restricted SQL role denies " + statement.split()[0], denial.returncode != 0 and "42501" in denial.stderr)

    policy_test = batch(track(16, 115))
    approve(owner_a, policy_test)
    sql("""update learner_private.policy_versions set policy_status='approved' where policy_version='p03-synthetic-v1';""")
    try:
        submit(policy_test, a, "REJECTED", "POLICY_BLOCKED")
    finally:
        sql("""update learner_private.policy_versions set policy_status='draft' where policy_version='p03-synthetic-v1';""")
    check("marking a synthetic policy approved cannot enable it as a production policy", state(owner_a) == "16:16:16")

    timings = []
    for i in range(20):
        perf = batch(*(track(16 + i * 10 + j, 120 + i) for j in range(10)))
        approve(owner_a, perf)
        started = time.perf_counter()
        submit(perf, a, "COMMITTED")
        timings.append((time.perf_counter() - started) * 1000)
    p95 = sorted(timings)[18]
    print(f"MEASURE 20 serial HTTP batches x 10 events, p50={statistics.median(timings):.1f} ms "
          f"p95={p95:.1f} ms max={max(timings):.1f} ms lock timeout HTTP={lock_ms:.1f} ms", flush=True)
    check("performance run preserves contiguous owner sequences", state(owner_a) == "216:216:216")
    maximum = batch(*(track(216 + j, 140) for j in range(100)))
    approve(owner_a, maximum)
    started = time.perf_counter()
    full = submit(maximum, a, "COMMITTED")
    print(f"MEASURE 100-event ceiling HTTP batch={(time.perf_counter() - started) * 1000:.1f} ms", flush=True)
    check("maximum legal batch commits 100 ordered receipts with no sequence gaps",
          len(full["receipts"]) == 100 and state(owner_a) == "316:316:316")
    allowed(owner_b, b, batch(track(2, 25261, zone_b) | {"policy_version": "srs-v1-draft"}),
            "REJECTED", "POLICY_BLOCKED")
    check("draft SRS policy cannot authorize an otherwise supported event", state(owner_b) == "2:2:2")

    sql(f"update learner_private.learner_profiles set timezone='UTC' where learner_id='{owner_a}';")
    check("session history keeps the original local fields after profile reprovisioning",
          rpc("get_my_sessions", {"requested_session_id": session_a}, a)[1][0]["timezone"] == zone_a
          and submit(pair, a, "ALREADY_COMMITTED")["committed_revision"] == 3)

    logout_status, _ = request(auth_url + "/logout", {}, a)
    check("a revoked GoTrue session cannot read or retry while the original JWT is unexpired",
          logout_status in (200, 204) and get_receipt(r["event_id"], a)[0] in (401, 403)
          and rpc("submit_learning_events", initial, a)[0] in (401, 403)
          and rpc("get_my_sessions", {}, b)[0] == 200)

    logs = subprocess.run(compose + ["logs", "--no-color"], capture_output=True, check=True, timeout=10).stdout
    check("service logs omit tokens, credentials and evidence canaries",
          all(value.encode() not in logs for value in sensitive + ["P03-EVIDENCE-CANARY"]))
    check("no review or vocabulary schedule rows created",
          sql("""select (select count(*) from learner_private.vocabulary_state)
                  + (select count(*) from learner_private.review_history);""") == "0")


if __name__ == "__main__":
    main()
