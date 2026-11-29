"""Run P04 vectors through GoTrue and the PostgREST commit endpoint."""
import base64
import json
import statistics
import subprocess
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import p03_http as lab
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1] / "p04"
sys.path.insert(0, str(ROOT))
from lexical import NORMALIZER, lexical_identity

POLICY = "learning-policy-v1"
ZONE = "Asia/Ho_Chi_Minh"
OPEN = {"skill": "vocabulary", "activity_type": "P04-fixture", "goal": "Synthetic recall",
        "environment": "local", "duration_seconds": 0}
COLUMNS = ("level", "review_stage", "last_outcome", "last_review_date", "next_review_date",
           "review_count", "lapse_count", "last_advanced_date")
VECTORS = {r["id"]: r for r in json.loads((ROOT / "acceptance.json").read_text())}
# Preserve calendar boundaries while the frozen fixture timeline still contains future observations.
SHIFT = timedelta(days=365 if datetime.now(timezone.utc).date() <= date(2027, 2, 1) else 0)
RESPONSE = json.loads((lab.docs / "p04/schemas/v2/batch-response.schema.json").read_text())
Draft202012Validator.check_schema(RESPONSE)
lab.validators["batch-response"] = Draft202012Validator(RESPONSE, registry=lab.registry,
                                                        format_checker=FormatChecker())


def uid():
    return str(uuid.uuid4())


def batch(*events):
    return {"batch_id": uid(), "events": list(events)}


def fresh_token(token, owner, learner="A"):
    claims = token.split(".")[1]
    expires = json.loads(base64.urlsafe_b64decode(claims + "=" * (-len(claims) % 4)))["exp"]
    if expires - time.time() > 60:
        return token
    token, authenticated = lab.token_for(learner)
    assert authenticated == owner
    return token


def date_value(day):
    return (date.fromisoformat(day) - SHIFT).isoformat()


def event(kind, rev, payload, session, instant, zone=ZONE, **extra):
    local = instant.astimezone(ZoneInfo(zone))
    fields = {
        "event_id": uid(), "event_type": kind, "expected_revision": rev,
        "contract_version": 1, "policy_version": POLICY, "session_id": session,
        "observed_at": instant.isoformat().replace("+00:00", "Z"),
        "local_date": local.date().isoformat(), "timezone": zone,
        "utc_offset_seconds": int(local.utcoffset().total_seconds()), "payload": payload,
    }
    return fields | extra


def observed(day, second=0):
    return datetime.fromisoformat(date_value(day) + "T05:00:00+00:00") + timedelta(seconds=second)


def intro_payload(expression, *, scheduled=True, sense="x", pos="noun"):
    normalized, key = lexical_identity(expression, pos, sense)
    return {"expression": expression, "normalized_expression": normalized, "entry_key": key,
            "pos": pos, "sense_key": sense, "normalization_version": NORMALIZER,
            "kind": "vocabulary", "meaning_vi": "nghĩa tổng hợp", "schedule_requested": scheduled}


def assessment(key, outcome, **extra):
    return {"entry_key": key, "assessment_kind": "review", "outcome": outcome,
            "assistance": "hint" if outcome == "assisted" else "none",
            "new_context": outcome == "productive", "evidence": "Synthetic bounded response"} | extra


def attest(owner, e, introduction, *, eligible=True, actual=True, independent=None,
           outcome=None, new_context=None, observation=None):
    """Only the operator may attest. Intent approval and observation proof are independent."""
    p = e["payload"]
    if e["event_type"] == "ITEM_INTRODUCED":
        assert (p["normalized_expression"], p["entry_key"]) == lexical_identity(
            p["expression"], p["pos"], p["sense_key"])
    assessed = e["event_type"] == "ITEM_ASSESSED"
    if outcome is None and assessed:
        outcome = p["outcome"]
    if independent is None:
        independent = assessed and p["assistance"] == "none"
    if new_context is None:
        new_context = assessed and p["new_context"]
    outcome = lab.sql_value(outcome) if outcome is not None else "null"
    document = lab.sql_value(json.dumps(e))
    lab.sql(f"""
      insert into ielts_p04_private.p04_observations values
        ('{owner}', '{observation or uid()}', '{e["event_id"]}', '{introduction}',
         {document}, {eligible!s}, {actual!s}, {independent!s}, {outcome}, {new_context!s});
    """)


def approve(owner, request, *, validate=True):
    if validate:
        lab.approve(owner, request)
        return
    events = lab.sql_value(json.dumps(request["events"]))
    lab.sql(f"""insert into ielts_p03_private.synthetic_save_intents
      select learner_id, '{request["batch_id"]}', {events}, consent_version,
        now() + interval '1 minute', false from learner_private.learner_profiles
      where learner_id='{owner}';""")


def open_session(owner, token, rev, at, zone=ZONE):
    session = uid()
    e = event("SESSION_OPENED", rev, OPEN, session, at, zone, policy_version="p03-synthetic-v1")
    receipt = lab.allowed(owner, token, batch(e))
    return session, receipt


def revision(owner):
    return int(lab.state(owner).split(":")[0])


def snapshot(owner, key):
    return json.loads(lab.sql(f"""
      select jsonb_build_object('state', (select to_jsonb(v) from learner_private.vocabulary_state v
        where v.learner_id='{owner}' and v.entry_key={lab.sql_value(key)}),
        'history', coalesce((select jsonb_agg(to_jsonb(h) || jsonb_build_object(
          'policy_version', e.policy_version, 'payload', e.payload, 'session_id', e.session_id,
          'committed_revision', e.committed_revision) order by e.commit_sequence)
          from learner_private.review_history h join learner_private.learning_events e using (learner_id,event_id)
          where h.learner_id='{owner}' and h.entry_key={lab.sql_value(key)}), '[]'::jsonb));
    """))


def check_history(latest, before, after, e, expected, owner):
    actual = [
        latest["timing"], latest["counted_review"], latest["counted_lapse"],
        latest["previous_level"], latest["previous_stage"], latest["previous_due"],
        latest["new_level"], latest["new_stage"], latest["new_due"],
    ]
    assert actual == expected + [before["level"], before["review_stage"], before["next_review_date"],
                                  after["level"], after["review_stage"], after["next_review_date"]], actual
    assert latest["outcome"] == e["payload"]["outcome"]
    assert latest["assessment_kind"] == e["payload"]["assessment_kind"]
    assert latest["local_date"] == e["local_date"]
    assert latest["event_id"] == e["event_id"] and latest["session_id"] == e["session_id"]
    assert latest["learner_id"] == owner and latest["entry_key"] == e["payload"]["entry_key"]
    assert latest["payload"] == e["payload"] and latest["policy_version"] == POLICY
    assert latest["committed_revision"] == after["revision"]


def receipts_match(a, b):
    return all({k: v for k, v in original.items() if k != "status"} ==
               {k: v for k, v in retry.items() if k != "status"}
               for original, retry in zip(a["receipts"], b["receipts"], strict=True))


def exercise_vectors(owner, token):
    rev = revision(owner)
    branches = set(VECTORS) - {r["prior"] for r in VECTORS.values()}
    coverage = set()
    timings = []
    for branch in sorted(branches):
        token = fresh_token(token, owner)
        session, _ = open_session(owner, token, rev, observed("2026-11-28"))
        rev += 1
        cases = []
        case = VECTORS[branch]
        while case:
            cases.append(case)
            case = VECTORS.get(case["prior"])
        # Give the first branch a known key for the corruption/recovery probe.
        payload = intro_payload("R01" if branch == min(branches) else branch)
        key = payload["entry_key"]
        introduction = None
        batches = {}
        for case in reversed(cases):
            token = fresh_token(token, owner)
            case_id, action = case["id"], case["observation"]
            instant = observed(case["date"], int(case_id[1:]))
            before = snapshot(owner, key)
            if action.startswith("exact retry"):
                request, original = batches["R17"]
                lab.sql(f"update ielts_p03_private.synthetic_save_intents set revoked=true "
                        f"where learner_id='{owner}' and batch_id='{request['batch_id']}'")
                result = lab.submit(request, token, "ALREADY_COMMITTED")
                assert result["policy_version"] == POLICY and receipts_match(original, result)
                assert revision(owner) == rev
            else:
                if action == "introduction":
                    e = event("ITEM_INTRODUCED", rev, payload, session, instant, source=lab.source)
                    introduction = e["event_id"]
                elif action == "unassessed encounter":
                    e = event("ITEM_REENCOUNTERED", rev, {"entry_key": key, "evidence_type": "encounter"},
                              session, instant, source=lab.source_two)
                else:
                    outcome = {"distinct failed": "failed", "assisted after due recall": "assisted",
                               "late independent success at current revision": "recalled"}.get(action, action)
                    if case_id == "R27":
                        outcome = "not_assessed"
                    e = event("ITEM_ASSESSED", rev, assessment(key, outcome), session, instant,
                              source=lab.source)
                request = batch(e)
                attest(owner, e, introduction)
                approve(owner, request, validate=case_id != "R27")
                started = time.perf_counter()
                if case_id == "R22":
                    lab.submit(request, token, "CONFLICT", "STALE_SESSION_OBSERVATION")
                elif case_id == "R27":
                    lab.submit(request, token, "REJECTED", "INVALID_EVENT_DATA")
                else:
                    result = lab.submit(request, token, "COMMITTED")
                    assert result["policy_version"] == POLICY and result["committed_revision"] == rev + 1
                    assert result["receipts"][0]["event_id"] == e["event_id"]
                    assert result["receipts"][0]["commit_sequence"] == rev + 1
                    batches[case_id] = request, result
                    rev += 1
                    if case["history"]:
                        timings.append((time.perf_counter() - started) * 1000)
            actual = snapshot(owner, key)
            if case["state"] is not None:
                expected = [date_value(v) if isinstance(v, str) and v[:4].isdigit() else v for v in case["state"]]
                assert [actual["state"][col] for col in COLUMNS] == expected, (case_id, actual["state"], expected)
                assert actual["state"]["revision"] == rev
            else:
                assert actual["state"] == before["state"]
            assert actual["state"]["policy_version"] == POLICY
            if case["history"]:
                assert actual["history"][:-1] == before["history"]
                check_history(actual["history"][-1], before["state"], actual["state"], e, case["history"], owner)
            else:
                assert actual["history"] == before["history"]
            assert revision(owner) == rev
            if case_id not in coverage:
                lab.check(f"{case_id} {'/'.join(case['rules'])}", True)
            coverage.add(case_id)
    assert coverage == set(VECTORS)
    print(f"MEASURE {len(timings)} single-assessment HTTP transactions, "
          f"p50={statistics.median(timings):.2f} ms p95={statistics.quantiles(timings, n=20, method='inclusive')[18]:.2f} ms "
          f"max={max(timings):.2f} ms", flush=True)
    print(f"MEASURE acceptance timeline offset {-SHIFT.days} calendar days", flush=True)
    return token


def probe(owner, token, e, introduction, status, code, *, check_expiry=False, **proof):
    key = e["payload"]["entry_key"]
    before = snapshot(owner, key)
    rev = revision(owner)
    attest(owner, e, introduction, **proof)
    request = batch(e)
    lab.approve(owner, request)
    if check_expiry:
        # PostgREST allows clock skew. The RPC must still enforce the exact expiry.
        expired = lab.rewrite_claims(token, exp=int(time.time()) - 1)
        http_status, rejection = lab.rpc("submit_learning_events", request, expired)
        assert (http_status, rejection.get("code")) == (403, "42501")
        assert revision(owner) == rev and snapshot(owner, key) == before
        assert lab.get_receipt(e["event_id"], token) == (200, None)
        token = fresh_token(expired, owner)
    result = lab.submit(request, token, status, code)
    assert snapshot(owner, key) == before and revision(owner) == rev
    assert lab.get_receipt(e["event_id"], token) == (200, None)
    if check_expiry:
        lab.check("recent JWT expiry reproduces HTTP 403 and fresh sign-in reaches the same batch's evidence gate", True)
    return result


def robustness(owner, token, other, other_token):
    token = fresh_token(token, owner)
    rev = revision(owner)
    at = datetime(2026, 6, 1, tzinfo=timezone.utc)
    session, old = open_session(owner, token, rev, at)
    alt_session, _ = open_session(owner, token, rev + 1, at)
    rev += 2
    legacy_key = lab.sql(f"""select entry_key from learner_private.learning_items
      where learner_id='{owner}' and normalization_version='p03-synthetic-ascii-v1' limit 1""")
    assert legacy_key
    legacy = event("ITEM_ASSESSED", rev, assessment(legacy_key, "recalled"), session, at, source=lab.source)
    probe(owner, token, legacy, uid(), "REJECTED", "ITEM_IDENTITY_NOT_VERIFIED")
    lab.check("legacy observation requires verified identity and known history", True)

    for display, pos, sense, expected in [
        ("  ＢＡＮＫ\u00a0  ", "noun", "x", "bank|noun|x"),
        ("Straße", "noun", "x", "strasse|noun|x"),
        (" A%|Ｂ ", "noun", "x", "a%25%7Cb|noun|x"),
        ("BANK", "noun", "finance", "bank|noun|finance"),
        ("bank", "verb", "x", "bank|verb|x"),
    ]:
        token = fresh_token(token, owner)
        payload = intro_payload(display, scheduled=False, sense=sense, pos=pos)
        e = event("ITEM_INTRODUCED", rev, payload, session, at, source=lab.source)
        attest(owner, e, e["event_id"], eligible=False)
        result = lab.allowed(owner, token, batch(e))
        rev += 1
        stored = json.loads(lab.sql(f"""select to_jsonb(i) from learner_private.learning_items i
          where learner_id='{owner}' and entry_key={lab.sql_value(expected)}"""))
        lab.check(f"D05 stored {expected} and preserved authored identity", result["committed_revision"] == rev
                  and stored["entry_key"] == expected and stored["expression"] == display
                  and stored["pos"] == pos and stored["sense_key"] == sense
                  and snapshot(owner, expected) == {"state": None, "history": []})
        if expected == "bank|noun|x":
            bank = e
    key = bank["payload"]["entry_key"]
    pending = event("ITEM_ASSESSED", rev, assessment(key, "recalled"), session, at, source=lab.source)
    probe(owner, token, pending, bank["event_id"], "REJECTED", "SRS_STATE_NOT_AVAILABLE")
    lab.check("assessment without schedule fails without creating one", True)
    lab.sql(f"""insert into learner_private.vocabulary_state (learner_id,entry_key,policy_version,revision)
      values ('{owner}',{lab.sql_value(key)},'srs-v1-draft',{rev});""")
    try:
        unknown = event("ITEM_ASSESSED", rev, assessment(key, "recalled"), session, at, source=lab.source)
        probe(owner, token, unknown, bank["event_id"], "REJECTED", "SRS_STATE_NOT_AVAILABLE")
        lab.check("unknown baseline counters and dates are preserved", True)
    finally:
        lab.sql(f"delete from learner_private.vocabulary_state where learner_id='{owner}' and entry_key={lab.sql_value(key)}")

    token = fresh_token(token, owner)
    payload = intro_payload("Proof")
    key = payload["entry_key"]
    denied = event("ITEM_INTRODUCED", rev, payload, session, at, source=lab.source)
    probe(owner, token, denied, denied["event_id"], "REJECTED", "SCHEDULE_ELIGIBILITY_REQUIRED", eligible=False)
    lab.check("schedule request alone cannot initialize state", True)
    forged = deepcopy(denied)
    forged["payload"]["normalized_expression"] = "fake"
    forged["payload"]["entry_key"] = "fake|noun|x"
    lab.allowed(owner, token, batch(forged), "REJECTED", "OBSERVATION_NOT_ATTESTED")
    lab.check("direct RPC rejects a forged normalized key even with exact save intent", revision(owner) == rev)

    for kind in ("collocation", "pattern"):
        ambiguous = event("ITEM_INTRODUCED", rev, intro_payload("bank", sense=kind) | {"kind": kind},
                          session, at, source=lab.source)
        probe(owner, token, ambiguous, ambiguous["event_id"], "REJECTED", "LEXICAL_IDENTITY_POLICY_BLOCKED")
    conflicting = event("ITEM_INTRODUCED", rev, intro_payload("bank") | {"meaning_vi": "conflicting sense"},
                        session, at, source=lab.source)
    probe(owner, token, conflicting, conflicting["event_id"], "CONFLICT", "IDENTITY_CONFLICT")
    lab.check("ambiguous cross-kind and conflicting meaning mappings are withheld", True)

    token = fresh_token(token, owner)
    intro = event("ITEM_INTRODUCED", rev, payload, session, at, source=lab.source)
    iid = intro["event_id"]
    e = event("ITEM_ASSESSED", rev + 1, assessment(key, "recalled"), session, at, source=lab.source)
    attest(owner, intro, iid)
    attest(owner, e, iid, independent=False)
    request = batch(intro, e)
    lab.allowed(owner, token, request, "REJECTED", "ASSESSMENT_EVIDENCE_REQUIRED")
    lab.check("valid introduction rolls back with invalid second event",
              revision(owner) == rev and snapshot(owner, key) == {"state": None, "history": []}
              and lab.get_receipt(iid, token) == (200, None))

    first = event("ITEM_ASSESSED", rev + 1, assessment(key, "recalled"), session, at, source=lab.source)
    observed_id = uid()
    attest(owner, first, iid, observation=observed_id)
    attempt = batch(intro, first)
    result = lab.allowed(owner, token, attempt)
    rev += 2
    before = snapshot(owner, key)
    lab.check("introduction and first assessment commit atomically at equal UTC instants",
              result["committed_revision"] == rev and before["state"]["revision"] == rev
              and before["history"][0]["timing"] == "initial")
    lab.check("receipt read after response loss returns committed SRS receipt",
              lab.get_receipt(first["event_id"], token)[1] ==
              (result["receipts"][1] | {"policy_version": POLICY}))
    changed = deepcopy(attempt)
    changed["events"][1]["payload"]["evidence"] += " changed"
    lab.submit(changed, token, "CONFLICT", "BATCH_MISMATCH")
    lab.check("same event and batch with changed content does not mutate SRS", snapshot(owner, key) == before)

    repeated = event("ITEM_ASSESSED", rev, assessment(key, "recalled"), session, at, source=lab.source)
    try:
        attest(owner, repeated, iid, observation=observed_id)
    except subprocess.CalledProcessError as error:
        assert "p04_observations_pkey" in error.stderr
    else:
        raise AssertionError("Operator could rebind an already attested observation")
    lab.allowed(owner, token, batch(repeated), "REJECTED", "OBSERVATION_NOT_ATTESTED")
    lab.check("stable trusted observation identity cannot produce a second assessment", snapshot(owner, key) == before)

    for name, outcome, overrides in [
        ("copied answer", "recalled", {"actual": False}),
        ("immediate echo", "recalled", {"independent": False}),
        ("assisted success as independent", "productive", {"independent": False}),
        ("unsupported mastery", "productive", {"outcome": "recalled"}),
        ("productive without verified new context", "productive", {"new_context": False}),
        ("missing answer as failure", "failed", {"actual": False}),
    ]:
        token = fresh_token(token, owner)
        e = event("ITEM_ASSESSED", rev, assessment(key, outcome), session, at, source=lab.source)
        probe(owner, token, e, iid, "REJECTED", "ASSESSMENT_EVIDENCE_REQUIRED",
              check_expiry=name == "productive without verified new context", **overrides)
        lab.check(f"evidence gate denies {name}", True)

    for changes in ({"outcome": "proficient"}, {"assessment_kind": "guessed"}):
        e = event("ITEM_ASSESSED", rev, assessment(key, "recalled") | changes, session, at, source=lab.source)
        candidate = batch(e)
        approve(owner, candidate, validate=False)
        lab.submit(candidate, token, "REJECTED",
                   "INVALID_EVENT" if "assessment_kind" in changes else "INVALID_EVENT_DATA")
    lab.check("invalid outcome and assessment kind rejected with exact synthetic authorization",
              snapshot(owner, key) == before and revision(owner) == rev)

    token = fresh_token(token, owner)
    for policy in ("srs-v1-draft", "unregistered-policy"):
        unsupported = event("ITEM_ASSESSED", rev, assessment(key, "recalled"), session, at,
                            source=lab.source, policy_version=policy)
        probe(owner, token, unsupported, iid, "REJECTED", "POLICY_BLOCKED")
    lab.check("draft and unregistered policies cannot commit", True)
    lab.sql("update learner_private.policy_versions set intervals_days='{1,2,3,7,16,31}' "
            "where policy_version='learning-policy-v1'")
    try:
        incompatible_settings = event("ITEM_ASSESSED", rev, assessment(key, "recalled"),
                                      session, at, source=lab.source)
        probe(owner, token, incompatible_settings, iid, "REJECTED", "POLICY_BLOCKED")
        lab.check("registry intervals must agree with the frozen reducer", True)
    finally:
        lab.sql("update learner_private.policy_versions set intervals_days='{1,2,3,7,16,30}' "
                "where policy_version='learning-policy-v1'")

    e = event("ITEM_ASSESSED", rev, assessment(key, "failed"), session, at, source=lab.source)
    attest(owner, e, iid)
    incompatible = event("TRACK_SELECTED", rev + 1, {"track_id": "P04-PROBE"}, session, at,
                         policy_version="p03-synthetic-v1")
    lab.allowed(owner, token, batch(e, incompatible), "REJECTED", "MIXED_BATCH_POLICIES")
    lab.check("a valid assessment rolls back when a following event uses an incompatible policy",
              snapshot(owner, key) == before and revision(owner) == rev
              and lab.get_receipt(e["event_id"], token) == (200, None))
    lab.submit(batch(e), token, "REJECTED", "SAVE_INTENT_REQUIRED")
    switched = e | {"session_id": alt_session}
    lab.allowed(owner, token, batch(switched), "REJECTED", "OBSERVATION_NOT_ATTESTED")
    lab.check("no exact intent and mismatched session evidence denied", snapshot(owner, key) == before)

    candidate = batch(e)
    lab.approve(owner, candidate)
    token = fresh_token(token, owner)
    lab.sql(f"update ielts_p03_private.synthetic_permissions set can_write=false where learner_id='{owner}'")
    try:
        for label, credential in [
            ("missing write permission", token),
            ("expired credentials", lab.rewrite_claims(token, exp=int(time.time()) - 120)),
            ("forged owner claim", lab.rewrite_claims(token, sub=other)),
            ("revoked or absent session", lab.rewrite_claims(token, session_id=uid())),
        ]:
            lab.check(label, lab.rpc("submit_learning_events", candidate, credential)[0] in (401, 403))
        lab.check("missing credentials", lab.rpc("submit_learning_events", candidate)[0] in (401, 403, 404))
        lab.check("receipt retry is still readable without write permission",
                  receipts_match(result, lab.submit(attempt, token, "ALREADY_COMMITTED")))
    finally:
        lab.sql(f"update ielts_p03_private.synthetic_permissions set can_write=true where learner_id='{owner}'")
    other_token = fresh_token(other_token, other, "B")
    lab.check("foreign learner cannot read assessment receipt", lab.get_receipt(first["event_id"], other_token) == (200, None))
    foreign = event("ITEM_ASSESSED", rev, assessment(key, "recalled"), lab.session_b, at, source=lab.source)
    probe(owner, token, foreign, iid, "REJECTED", "ACTIVE_SESSION_AND_SOURCE_REQUIRED")
    lab.check("foreign or unavailable session cannot receive a review", True)

    e = event("ITEM_ASSESSED", rev, assessment(key, "recalled"), session, at, source=lab.source_two)
    probe(owner, token, e, iid, "REJECTED", "ASSESSMENT_SOURCE_NOT_LINKED")
    later = event("ITEM_REENCOUNTERED", rev, {"entry_key": key, "evidence_type": "encounter"},
                  alt_session, at + timedelta(seconds=1), source=lab.source_two)
    attest(owner, later, iid)
    lab.allowed(owner, token, batch(later))
    rev += 1
    memberships = lab.sql(f"""select (select count(*) from learner_private.item_sources
      where learner_id='{owner}' and entry_key={lab.sql_value(key)}) || ':' || first_session_id::text
      from learner_private.learning_items where learner_id='{owner}' and entry_key={lab.sql_value(key)}""")
    lab.check("genuine encounter adds a citation and preserves first session and SRS",
              memberships == f"2:{session}" and snapshot(owner, key) == before)
    stale = event("ITEM_ASSESSED", rev, assessment(key, "recalled"), session, at, source=lab.source)
    probe(owner, token, stale, iid, "CONFLICT", "STALE_ITEM_OBSERVATION")
    lab.check("late item observation conflicts across otherwise valid sessions", True)

    for name, relation, timing, expected_code in [
        ("projection failure", "vocabulary_state", "after update", "TRANSACTION_FAILED"),
        ("deferred constraint failure", "review_history",
         "after insert on learner_private.review_history deferrable initially deferred", "INVALID_EVENT_DATA"),
    ]:
        token = fresh_token(token, owner)
        if timing == "after update":
            trigger = f"create trigger p04_probe {timing} on learner_private.{relation}"
            error = "P0001"
        else:
            trigger = f"create constraint trigger p04_probe {timing}"
            error = "23514"
        lab.sql(f"""create function ielts_p03_private.p04_probe() returns trigger language plpgsql as $$
            begin raise exception 'synthetic rollback probe' using errcode='{error}'; end $$;
          {trigger} for each row execute function ielts_p03_private.p04_probe();""")
        try:
            e = event("ITEM_ASSESSED", rev, assessment(key, "recalled"), session, at + timedelta(days=1),
                      source=lab.source)
            probe(owner, token, e, iid, "REJECTED", expected_code)
        finally:
            lab.sql(f"""drop trigger p04_probe on learner_private.{relation};
              drop function ielts_p03_private.p04_probe();""")
        lab.check(f"{name} rolls back review, ledger, revision and receipt", True)

    token = fresh_token(token, owner)
    other_token = fresh_token(other_token, other, "B")
    concurrency(owner, token, other, other_token, session, at, key, iid, rev)
    civil_time(owner, token)
    token = fresh_token(token, owner)
    lab.check("original P03 receipt survives later P04 writes",
              lab.get_receipt(old["receipts"][0]["event_id"], token)[1] ==
              (old["receipts"][0] | {"policy_version": "p03-synthetic-v1"}))
    status, _ = lab.request(lab.auth_url + "/logout", {}, token)
    lab.check("actual revoked session cannot recover P04 receipt",
              status in (200, 204) and lab.get_receipt(first["event_id"], token)[0] in (401, 403))


def concurrency(owner, token, other, other_token, session, at, key, iid, rev):
    requests = []
    for _ in range(2):
        e = event("ITEM_ASSESSED", rev, assessment(key, "recalled"), session, at + timedelta(days=1),
                  source=lab.source)
        attest(owner, e, iid)
        request = batch(e)
        lab.approve(owner, request)
        requests.append(request)
    wait_count = """select count(*) from pg_stat_activity where usename = 'authenticator'
      and wait_event_type = 'Lock' and query like '%submit_learning_events%';"""
    with ThreadPoolExecutor(max_workers=2) as pool:
        with lab.profile_lock(owner):
            jobs = [pool.submit(lab.rpc, "submit_learning_events", request, token) for request in requests]
            deadline = time.monotonic() + 0.6
            waiting = lab.sql(wait_count)
            while waiting != "2" and time.monotonic() < deadline:
                time.sleep(0.01)
                waiting = lab.sql(wait_count)
            lab.check("both P04 assessments wait on the same owner lock", waiting == "2")
        responses = [job.result() for job in jobs]
    assert [status for status, _ in responses] == [200, 200]
    assert {body["status"] for _, body in responses} == {"COMMITTED", "CONFLICT"}, responses
    assert [body.get("code") for _, body in responses if body["status"] == "CONFLICT"] == ["STALE_REVISION"]
    after = snapshot(owner, key)
    lab.check("two competing PostgreSQL assessments commit exactly once",
              after["state"]["review_stage"] == 1 and len(after["history"]) == 2
              and after["state"]["review_count"] == 2 and revision(owner) == rev + 1)

    other_rev = revision(other)
    other_scope, _ = open_session(other, other_token, other_rev, at, lab.zone_b)
    other_rev += 1
    foreign_session = event("ITEM_ASSESSED", rev + 1, assessment(key, "recalled"), other_scope,
                            at + timedelta(days=1), source=lab.source)
    probe(owner, token, foreign_session, iid, "REJECTED", "ACTIVE_SESSION_AND_SOURCE_REQUIRED")
    lab.check("another owner's real active session is unavailable to the writer", True)
    lab.sql(f"""insert into learner_private.source_refs
      (learner_id,source_ref_id,ref_kind,user_material_id,verification,evidence_locator)
      values ('{other}','{uid()}','user_material','P03-UNIT-FIXTURE','provisional','fixture/worksheet');""")
    foreign_e = event("ITEM_ASSESSED", other_rev, assessment(key, "recalled"), other_scope,
                      at + timedelta(hours=1), lab.zone_b, source=lab.source)
    probe(other, other_token, foreign_e, iid, "REJECTED", "ITEM_IDENTITY_NOT_VERIFIED")
    lab.check("owner-scoped item and attestation bind identities even with matching source metadata", True)

    intro = event("ITEM_INTRODUCED", other_rev, intro_payload("Concurrent B"), other_scope,
                  at + timedelta(hours=1), lab.zone_b, source=lab.source)
    attest(other, intro, intro["event_id"])
    candidate = batch(intro)
    lab.approve(other, candidate)
    with lab.profile_lock(owner):
        result = lab.submit(candidate, other_token, "COMMITTED")
    lab.check("other owner progresses while first owner holds a write lock",
              result["committed_revision"] == other_rev + 1)

    sql_admin = lab.psql.copy()
    sql_admin[sql_admin.index("-U") + 1] = "supabase_admin"
    identity = subprocess.run(sql_admin, input="set role authenticated; select current_user;",
                              text=True, capture_output=True, check=True, timeout=10)
    assert identity.stdout.strip() == "authenticated"
    for label, statement in (
        ("vocabulary_state insert", "insert into learner_private.vocabulary_state default values"),
        ("review_history insert", "insert into learner_private.review_history default values"),
        ("attestation insert", "insert into ielts_p04_private.p04_observations default values"),
        ("private reducer call", "select ielts_p03_private.p04_reduce(null,null,null,null,null,null)"),
    ):
        denial = subprocess.run(sql_admin, input=f"\\set VERBOSITY verbose\nset role authenticated; {statement};",
                                text=True, capture_output=True, check=False, timeout=10)
        lab.check("restricted SQL denies " + label,
                  denial.returncode != 0 and "42501" in denial.stderr)

    lab.check("forced RLS, non-login writer, explicit update grants and no role escalation", lab.sql("""
      select (select bool_and(relrowsecurity and relforcerowsecurity) from pg_class
        where oid in ('learner_private.vocabulary_state'::regclass, 'learner_private.review_history'::regclass,
          'ielts_p04_private.p04_observations'::regclass))
        and (select not rolbypassrls and not rolcanlogin and not rolsuper from pg_roles
          where rolname='ielts_p03_writer')
        and not has_table_privilege('ielts_p03_writer','learner_private.review_history','UPDATE')
        and not has_table_privilege('ielts_p03_writer','ielts_p04_private.p04_observations','INSERT')
        and not has_column_privilege('ielts_p03_writer','learner_private.vocabulary_state','policy_version','UPDATE')
        and not pg_has_role('authenticator','ielts_p03_writer','MEMBER');
    """) == "t")


def civil_time(owner, token):
    ny = "America/New_York"

    def provision(zone):
        lab.sql(f"update learner_private.learner_profiles set timezone='{zone}' where learner_id='{owner}'")

    def timeline(name, opening, zone, checks):
        credential = fresh_token(token, owner)
        provision(zone)
        at = datetime.fromisoformat(opening)
        session, _ = open_session(owner, credential, revision(owner), at, zone)
        p = intro_payload(name)
        e = event("ITEM_INTRODUCED", revision(owner), p, session, at, zone, source=lab.source)
        iid, key = e["event_id"], p["entry_key"]
        attest(owner, e, iid)
        lab.allowed(owner, credential, batch(e))
        for instant, assessment_zone, local_date, offset, count, due in checks:
            credential = fresh_token(credential, owner)
            provision(assessment_zone)
            e = event("ITEM_ASSESSED", revision(owner), assessment(key, "recalled"), session,
                      datetime.fromisoformat(instant), assessment_zone, source=lab.source)
            assert (e["local_date"], e["utc_offset_seconds"]) == (local_date, offset)
            if name == "DST" and offset == -18000:
                forged = e | {"event_id": uid(), "utc_offset_seconds": -14400}
                probe(owner, credential, forged, iid, "REJECTED", "INVALID_OBSERVATION_TIME")
                lab.check("DST wrong offset rejected at local ingress", True)
            attest(owner, e, iid)
            lab.allowed(owner, credential, batch(e))
            state = snapshot(owner, key)["state"]
            assert (state["last_review_date"], state["review_count"], state["next_review_date"]) == (
                local_date, count, due)
        lab.check(name, True)
        return key

    timeline("Vietnam and UTC midnight with repeated local dates", "2026-11-28T16:59:58+00:00", ZONE, [
        ("2026-11-28T16:59:59+00:00", ZONE, "2026-11-28", 25200, 1, "2026-11-29"),
        ("2026-11-28T17:00:00+00:00", ZONE, "2026-11-29", 25200, 2, "2026-12-01"),
        ("2026-11-28T19:00:00+00:00", ny, "2026-11-28", -18000, 2, "2026-12-01"),
        ("2026-11-29T00:01:00+00:00", ZONE, "2026-11-29", 25200, 2, "2026-12-01"),
        ("2026-11-29T05:00:00+00:00", ny, "2026-11-29", -18000, 2, "2026-12-01"),
    ])
    timeline("DST", "2026-11-01T05:29:59+00:00", ny, [
        ("2026-11-01T05:30:00+00:00", ny, "2026-11-01", -14400, 1, "2026-11-02"),
        ("2026-11-01T06:30:00+00:00", ny, "2026-11-01", -18000, 1, "2026-11-02"),
    ])
    key = timeline("Leap-day arithmetic", "2024-02-28T00:00:00+00:00", "UTC", [
        ("2024-02-28T00:00:00+00:00", "UTC", "2024-02-28", 0, 1, "2024-02-29"),
        ("2024-02-29T00:00:00+00:00", "UTC", "2024-02-29", 0, 2, "2024-03-02"),
    ])
    plan = lab.sql(f"""
      analyze learner_private.review_history;
      analyze learner_private.vocabulary_state;
      explain (analyze, buffers) select exists (
        select from learner_private.review_history where learner_id='{owner}'
        and entry_key={lab.sql_value(key)} and local_date='2024-02-29' and counted_review);
      explain (analyze, buffers) select * from learner_private.vocabulary_state
        where learner_id='{owner}' and entry_key={lab.sql_value(key)};
    """)
    print(plan, flush=True)
    print(lab.sql(f"""
      set enable_seqscan=off;
      explain (analyze, buffers) select exists (
        select from learner_private.review_history where learner_id='{owner}'
        and entry_key={lab.sql_value(key)} and local_date='2024-02-29' and counted_review);
      explain (analyze, buffers) select * from learner_private.vocabulary_state
        where learner_id='{owner}' and entry_key={lab.sql_value(key)};
    """), flush=True)

def main():
    a, owner = lab.token_for("A")
    b, other = lab.token_for("B")
    lab.sql(f"update learner_private.learner_profiles set timezone='{ZONE}' where learner_id='{owner}'")
    for display, expected in [
        ("  ＢＡＮＫ\u00a0  ", "bank|noun|x"), ("Straße", "strasse|noun|x"),
        (" A%|Ｂ ", "a%25%7Cb|noun|x"), ("Ⅰ\tΣς", "i σσ|noun|x"),
        ("İ \u2003ﬃ", "i\u0307 ffi|noun|x"), ("J\u030c", "j\u030c|noun|x"),
        ("cafÉ\u001c\u001f K", "café k|noun|x"), ("οὐ", "ου\u0313|noun|x"),
    ]:
        lab.check(f"D05 reference {display!a}", lexical_identity(display, "noun", "x")[1] == expected)
    a = exercise_vectors(owner, a)
    robustness(owner, a, other, b)
    logs = subprocess.run(lab.compose + ["logs", "--no-color"], capture_output=True,
                          check=True, timeout=10).stdout
    lab.check("P04 service logs omit credentials, bearer tokens and the assessment evidence canary",
              all(value.encode() not in logs for value in [*lab.sensitive, "Synthetic bounded response"]))


if __name__ == "__main__":
    main()
