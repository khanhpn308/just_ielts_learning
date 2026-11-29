"""Verify retrieval through real GoTrue/PostgREST and committed learning transactions."""
import base64
import json
import os
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import p03_http as lab
import p04_http as srs
from jsonschema import Draft202012Validator, FormatChecker

VERSION = "selective-retrieval-v1"
API = "ielts_p05_api"
RETRIEVAL_URL = os.environ["P05_REST_URL"]
assert RETRIEVAL_URL.startswith("http://127.0.0.1:")
SCHEMAS = lab.docs / "p05/schemas/v1"
validators = {}
for key in ("request", "response"):
    schema = json.loads((SCHEMAS / f"{key}.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    validators[key] = Draft202012Validator(schema, format_checker=FormatChecker())


def document(operation, filters=None, **page):
    return {"version": VERSION, "operation": operation, "filters": filters or {}, **page}


def rpc(name, payload, token, profile=API):
    return lab.request(RETRIEVAL_URL + "/rpc/" + name, payload, token, {"Content-Profile": profile})


def direct(token, request):
    return rpc("retrieve_v1", {"request": request}, token)


def query(token, operation, filters=None, **page):
    request = document(operation, filters, **page)
    status, response = direct(token, request)
    assert status == 200, (operation, status, response)
    validators["response"].validate(response)
    if response["status"] == "OK":
        validators["request"].validate(request)
        assert response["returned_count"] == len(response["records"]) <= response["limit"]
        assert response["total_matching"] >= response["returned_count"]
    return response


def records(token, operation, filters=None, **page):
    reply = query(token, operation, filters, **page)
    assert reply["status"] == "OK", (operation, reply)
    return reply["records"]


def history_hash():
    result = {}
    for name in ("learner_profiles", "learning_events", "submission_batches", "learning_items",
                 "vocabulary_state", "study_sessions", "review_history", "error_groups", "error_occurrences",
                 "item_sources", "track_state", "unit_progress", "topic_progress", "practice_attempts",
                 "attempt_items", "source_refs", "error_retests", "import_batches"):
        result[name] = lab.sql(f"""
          select encode(sha256(convert_to(coalesce(string_agg(to_jsonb(t)::text,E'\\n'
            order by to_jsonb(t)::text collate "C"),''),'UTF8')),'hex') from learner_private.{name} t;
        """)
    return result


DAY = datetime(2025, 3, 1, 16, 59, 55, tzinfo=timezone.utc)
NEXT_DAY = "2025-03-02"
DATES = {"from": "2025-03-01", "to": "2025-03-04"}
A_SOURCE = "a0a00000-0000-4000-8000-000000000001"


def canonical_fixture(a, owner):
    e1 = srs.uid()
    first = srs.event("SESSION_OPENED", srs.revision(owner), srs.OPEN | {"skill": "mixed"},
                      e1, DAY, policy_version="p03-synthetic-v1")
    lab.allowed(owner, a, srs.batch(first))
    # Same frozen civil day, distinct sessions.
    second, _ = srs.open_session(owner, a, srs.revision(owner), DAY + timedelta(seconds=1))
    state = {}
    for phrase, pos, sense, session in (
        ("P05 alpha", "noun", "x", e1), ("P05 beta", "noun", "x", e1),
        ("P05 beta", "noun", "y", second), ("P05 beta", "verb", "x", second),
        ("P05 unscheduled", "noun", "x", second),
    ):
        payload = srs.intro_payload(phrase, pos=pos, sense=sense, scheduled=phrase != "P05 unscheduled")
        event = srs.event("ITEM_INTRODUCED", srs.revision(owner), payload, session,
                          DAY + timedelta(seconds=2), source=lab.source)
        srs.attest(owner, event, event["event_id"], eligible=payload["schedule_requested"])
        lab.allowed(owner, a, srs.batch(event))
        state[payload["entry_key"]] = event

    key = "p05 alpha|noun|x"
    intro = state[key]["event_id"]
    for offset, outcome in ((5, "failed"), (6, "failed"), (7, "productive")):
        event = srs.event("ITEM_ASSESSED", srs.revision(owner), srs.assessment(key, outcome),
                          e1, DAY + timedelta(seconds=offset), source=lab.source)
        srs.attest(owner, event, intro)
        lab.allowed(owner, a, srs.batch(event))
    encounter = srs.event("ITEM_REENCOUNTERED", srs.revision(owner),
                          {"entry_key": key, "evidence_type": "review"},
                          second, DAY + timedelta(seconds=8), source=lab.source_two)
    # The P04 fixture operator separately attests this new relationship.
    srs.attest(owner, encounter, intro)
    lab.allowed(owner, a, srs.batch(encounter))
    attempt_id, group_id = srs.uid(), srs.uid()
    practice_ref = srs.uid()
    practice_source = {
        "ref_kind": "user_material", "user_material_id": "P05-PRACTICE-FIXTURE",
        "verification": "provisional", "evidence_locator": "fixture/p05-practice",
    }
    lab.sql(f"""
      insert into learner_private.source_refs
        (learner_id,source_ref_id,ref_kind,user_material_id,verification,evidence_locator)
      values ('{owner}','{practice_ref}','user_material','P05-PRACTICE-FIXTURE','provisional','fixture/p05-practice');
      insert into ielts_p03_private.synthetic_source_scopes
        (learner_id,source_ref_id,practice_scope,required_item_ids)
      values ('{owner}','{practice_ref}','P05-SCOPE',array['Q1','Q2']);
    """)
    for ix in range(2):
        attempt = {
            "attempt_id": attempt_id if ix == 0 else srs.uid(), "skill": "reading", "scope": "P05-SCOPE",
            "attempt_type": "unseen" if ix == 0 else "repeat", "evidence_medium": "text",
            "assessment_status": "qualitative",
            "items": [{"item_id": "Q1", "response_excerpt": "CANARY-UNRELEASED-RESPONSE-P05",
                       "verification": "provisional", "outcome": "observed"}],
        }
        e = srs.event("ATTEMPT_RECORDED", srs.revision(owner), attempt, e1,
                      DAY + timedelta(seconds=9 + ix), policy_version="p03-synthetic-v1", source=practice_source)
        lab.allowed(owner, a, srs.batch(e))
    for ix in range(2):
        error = {
            "group_id": group_id, "error_id": srs.uid(), "error_signature": "reading:p05-scope",
            "signature_version": "p03-synthetic-category-v1", "skill": "reading", "category": "p05-scope",
            "observed_evidence": "CANARY-UNRELEASED-EVIDENCE-P05", "suspected_cause": "Possible scope issue",
            "original_answer": "CANARY-UNRELEASED-ANSWER-P05", "attempt_id": attempt_id, "attempt_item_id": "Q1",
        }
        e = srs.event("ERROR_OBSERVED", srs.revision(owner), error, e1, DAY + timedelta(seconds=11 + ix),
                      policy_version="p03-synthetic-v1", source=practice_source)
        lab.allowed(owner, a, srs.batch(e))
    checkpoint = srs.event("SESSION_PAUSED", srs.revision(owner),
        {"current_item": "Q2", "next_action": "Review the unfinished prompt"},
        e1, DAY + timedelta(seconds=20), policy_version="p03-synthetic-v1")
    receipt = lab.allowed(owner, a, srs.batch(checkpoint))["receipts"][0]
    return e1, second, group_id, state, receipt["event_id"]


def check_denials(a, b, owner_a, owner_b, session, receipt, item):
    request = document("get_my_profile")
    foreign_config = dict(line.split("=", 1) for line in Path(lab.foreign_env).read_text().splitlines())
    foreign_token, _ = lab.token_for("A", lab.foreign_auth_url, foreign_config, "foreign installation")
    for label, bearer in (
        ("anonymous", None),
        ("invalid signature", a.rsplit(".", 1)[0] + "." + lab.b64(bytes(32))),
        ("expired credential", lab.rewrite_claims(a, exp=int(time.time()) - 60)),
        ("issuer mismatch", lab.rewrite_claims(a, iss="http://other.invalid")),
        ("forged owner", lab.rewrite_claims(a, sub=owner_b)),
        ("missing live session", lab.rewrite_claims(a, session_id=srs.uid())),
        ("OAuth credential", lab.rewrite_claims(a, client_id=srs.uid())),
        ("independent installation JWT", foreign_token),
    ):
        lab.check("P05 denies " + label, direct(bearer, request)[0] in (401, 403, 404))

    retired, _ = lab.token_for("B")
    payload = retired.split(".")[1]
    sid = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))["session_id"]
    auth_psql = [arg if arg != "postgres" or lab.psql[i-1] != "-U" else "supabase_admin"
                 for i, arg in enumerate(lab.psql)]
    subprocess.run(auth_psql, input=f"delete from auth.sessions where id='{sid}';",
                   text=True, capture_output=True, check=True, timeout=10)
    lab.check("P05 denies a genuinely revoked Auth session", direct(retired, request)[0] in (401, 403))
    lab.sql(f"delete from ielts_p05_private.read_permits where learner_id='{owner_a}' and operation='get_review_history'")
    lab.check("P05 direct RPC checks operation permit separately",
              direct(a, document("get_review_history"))[0] == 403 and direct(a, request)[0] == 200)
    lab.sql(f"insert into ielts_p05_private.read_permits values ('{owner_a}','get_review_history',true)")
    lab.sql(f"update ielts_p03_private.synthetic_permissions set can_read_receipts=false where learner_id='{owner_a}'")
    lab.check("P05 receipt still requires current P03 receipt rights",
              direct(a, document("get_event_receipt", {"event_id": receipt}))[0] == 403)
    lab.sql(f"update ielts_p03_private.synthetic_permissions set can_read_receipts=true where learner_id='{owner_a}'")
    lab.check("P05 foreign and absent scoped references are indistinguishable",
              records(b, "get_session_summary", {"session_id": session}) == []
              and records(b, "get_event_receipt", {"event_id": receipt}) == []
              and records(b, "get_item_state", {"entry_keys": [item]})[0]["found"] is False
              and records(b, "get_recent_vocabulary", {"session_id": session, "source_ref_id": A_SOURCE}) == []
              and records(b, "list_studied_items", {"source_ref_id": A_SOURCE, **DATES}) == [])
    lab.check("P05 rejects submitted owner fields", direct(a, request | {"learner_id": owner_b})[1]["code"] == "INVALID_REQUEST")
    raw = b'{"request":{"version":"selective-retrieval-v1","operation":"get_due_reviews","filters":{"as_of":"2025-01-01","as_of":"2025-01-02"}}}'
    lab.check("P05 rejects duplicate nested filter fields at direct REST",
              rpc("retrieve_v1", raw, a)[1]["code"] == "DUPLICATE_FIELD")
    for relation in ("learning_events", "vocabulary_state", "p04_observations", "installation"):
        status, _ = rpc(relation, {}, a)
        assert status == 404
    status, _ = lab.request(RETRIEVAL_URL + "/learning_events", {}, a, {"Content-Profile": "learner_private"})
    lab.check("P05 private schema unavailable in Data API", status in (403, 404, 406))
    lab.check("P05 listener does not expose the older internal read or write schemas",
              rpc("get_my_profile", {}, a, "ielts_p02_api")[0] == 406
              and rpc("get_event_receipt", {"requested_event_id": receipt}, a, "ielts_p03_api")[0] == 406
              and rpc("submit_learning_events", {}, a, "ielts_p03_api")[0] == 406)
    authz = lab.sql("""
      select not r.rolcanlogin and not r.rolbypassrls and not r.rolsuper and not r.rolinherit
        and not pg_has_role('authenticated','ielts_p05_reader','MEMBER')
        and not has_schema_privilege('authenticated','ielts_p05_private','USAGE')
        and not has_schema_privilege('ielts_p05_reader','ielts_p05_api','CREATE')
        and not has_schema_privilege('ielts_p05_reader','ielts_p04_private','USAGE')
        and not has_any_column_privilege('authenticated','learner_private.learning_events','SELECT,INSERT,UPDATE')
        and not has_column_privilege('ielts_p05_reader','learner_private.learning_events','payload','SELECT')
        and not has_column_privilege('ielts_p05_reader','learner_private.error_occurrences','original_answer','SELECT')
        and not has_function_privilege('ielts_p05_reader','ielts_p03_api.submit_learning_events(json)','EXECUTE')
        and not exists (select from pg_policies pp join pg_namespace n on n.nspname=pp.schemaname
          join pg_class c on c.relnamespace=n.oid and c.relname=pp.tablename
          where pp.policyname like 'p05_%' and n.nspname <> 'auth' and not c.relforcerowsecurity)
      from pg_roles r where r.rolname='ielts_p05_reader';
    """)
    lab.check("P05 reader has no write, escalation, payload or attestation privileges and RLS is forced", authz == "t")
    for statement in (
        "select event_id from learner_private.learning_events",
        "insert into learner_private.review_history default values",
        "select cursor_key from ielts_p05_private.installation",
        "select event_id from ielts_p04_private.p04_observations",
        "create table ielts_p05_api.unexpected (n integer)",
    ):
        try:
            lab.sql(f"begin; set local role authenticated; {statement}; rollback;")
        except subprocess.CalledProcessError as error:
            assert "permission denied" in error.stderr
        else:
            raise AssertionError("restricted direct SQL allowed")
    lab.check("P05 direct PostgreSQL denies tables, keys, writes and DDL", True)


def check_queries(a, b, session, second, group, introduced, receipt):
    key = "p05 alpha|noun|x"
    valid_keys = list(introduced)
    reads = []
    call = lambda op, f=None, **page: query(a, op, f, **page)
    f = {"as_of": NEXT_DAY}
    due = call("get_due_reviews", f, limit=100, large_page=True)
    by_key = {r["entry_key"]: r for r in due["records"]}
    current = call("get_item_state", {"entry_keys": valid_keys + ["p05 absent|noun|x"]})
    state = {r["entry_key"]: r for r in current["records"]}
    lab.check("P05 due includes due-today, strictly separates overdue and excludes unknown schedules",
              by_key["p05 beta|noun|x"]["next_review_date"] == NEXT_DAY and key not in by_key
              and "p05 unscheduled|noun|x" not in by_key and
              call("get_due_reviews", f | {"overdue_only": True})["total_matching"] == due["meta"]["overdue"])
    lab.check("P05 exact lexical lookup preserves POS, sense, normalization and known versus unknown",
              len(state) == 6 and state["p05 alpha|noun|x"]["srs"]["lapse_count"] == 2
              and state["p05 unscheduled|noun|x"]["srs"] is None and not state["p05 absent|noun|x"]["found"]
              and state["p05 beta|verb|x"]["item"]["pos"] == "verb"
              and state["p05 beta|noun|y"]["item"]["sense_key"] == "y"
              and state["p05 beta|noun|y"]["item"]["normalization_version"] == srs.NORMALIZER)
    reads.append(current)
    first_intro = records(a, "get_recent_vocabulary", {"session_id": session})
    second_intro = records(a, "list_studied_items", {"session_id": second, "kind": "vocabulary"})
    lab.check("P05 same-day session recaps preserve exact first membership",
              {r["entry_key"] for r in first_intro} == {key, "p05 beta|noun|x"}
              and {r["entry_key"] for r in second_intro} == set(valid_keys) - {key, "p05 beta|noun|x"}
              and {r["first_studied_date"] for r in first_intro + second_intro} == {"2025-03-01"})
    seen = records(a, "get_recent_vocabulary", {"session_id": second, "activity": "encounters"})
    links = records(a, "list_studied_items", {"session_id": second, "activity": "source_links"})
    assessed = records(a, "list_studied_items", {"session_id": session, "activity": "assessments"})
    lab.check("P05 encounters, source links and assessments use separate views",
              [r["entry_key"] for r in seen] == [key]
              and any(r["entry_key"] == key and r["source"]["user_material_id"] == "P03-REVIEW-FIXTURE" for r in links)
              and [r["outcome"] for r in assessed] == ["failed", "failed", "productive"])
    days = records(a, "get_review_history", {"entry_keys": [key], "session_id": session})
    lab.check("P05 review references, frozen local dates, prior/new state and count flags are preserved",
              len(days) == 3 and {r["local_date"] for r in days} == {NEXT_DAY}
              and all(r["policy_version"] == "learning-policy-v1" and r["session_id"] == session
                      and r["source_ref_id"] == A_SOURCE and r["timezone"] == "Asia/Ho_Chi_Minh" for r in days)
              and sum(r["counted_review"] for r in days) == 1 and sum(r["counted_lapse"] for r in days) == 2
              and {(r["previous_level"],r["new_level"]) for r in days} == {(0, 0), (0, 3)})
    forgotten = call("get_frequently_forgotten_items", DATES)
    failures = next(r for r in forgotten["records"] if r["entry_key"] == key)
    lab.check("P05 forgetting counts two failed assessments on one date as one failed day and one item",
              failures["failed_assessments"] == 2 and failures["failed_days"] == 1
              and failures["current_lapse_count"] == 2 and failures["current_level"] == 3
              and forgotten["meta"]["unique_failed_items"] == forgotten["total_matching"])
    open_errors = records(a, "get_open_errors", {"session_id": session, "skill": "reading"})
    recurring = records(a, "get_recurring_errors", {"session_id": session, "skill": "reading", **DATES})
    error_history = records(a, "get_error_history", {"group_id": group, "session_id": session})
    lab.check("P05 error groups count genuine occurrences, separate causes and preserve retest unknowns",
              open_errors == recurring and len(recurring) == 1 and recurring[0]["occurrences"] == 2
              and recurring[0]["status"] == "open" and recurring[0]["retest"] is None
              and all(r["verified_cause"] is None and r["suspected_cause"] == "Possible scope issue" for r in error_history)
              and len(error_history) == 2)
    attempt_rows = records(a, "get_attempt_history", {"session_id": session})
    lab.check("P05 practice separates recorded unseen/repeat and withholds unsupported D12 grades",
              {r["recorded_attempt_type"] for r in attempt_rows} == {"unseen", "repeat"}
              and all(r["verified_accuracy"] is None and r["acoustic_assessment"] is None
                      and r["evidence_coverage"] == {"recorded_items": 1, "items_with_outcomes": 1, "items_marked_verified": 0}
                      and not r["classification_verified"] and r["recorded_assessment_status"] == "qualitative"
                      for r in attempt_rows))
    session_rows = records(a, "get_session_summary", {"session_id": session, "skill": "mixed"})
    summary = session_rows[0]
    lab.check("P05 exact checkpoint preserves unfinished work and scoped activity",
              summary["status"] == "paused" and summary["current_item"] == "Q2"
              and summary["next_action"] == "Review the unfinished prompt"
              and summary["activity_counts"] == {"introductions": 2, "encounters": 0, "assessments": 3,
                                                  "error_occurrences": 2, "practice_attempts": 2}
              and {session, second}.issubset({r["session_id"] for r in records(a, "get_my_sessions")}))
    historical_receipt = lab.get_receipt(receipt, a)[1]
    lab.check("P05 receipt matches historical P03 wire semantics",
              records(a, "get_event_receipt", {"event_id": receipt}) == [historical_receipt])
    for section in ("tracks", "units", "topics"):
        reads.append(call("get_learning_roadmap", {"section": section}))
    report = call("get_progress_summary", DATES | {"grain": "day"})
    march2 = next(r for r in report["records"] if r["bucket_start"] == NEXT_DAY)
    lab.check("P05 analytics separates event counts, daily caps, unknown duration and current state",
              (march2["assessment_events"], march2["assessed_items"], march2["daily_counted_reviews"],
               march2["failed_assessments"], march2["lapses"]) == (3, 1, 1, 2, 2)
              and march2["study_seconds_known"] is None and report["meta"]["retention"] is None
              and report["meta"]["verified_practice_accuracy"] is None and "current_state" in report["meta"])
    week = records(a, "get_progress_summary", DATES | {"grain": "week"})
    month = records(a, "get_progress_summary", DATES | {"grain": "month"})
    lab.check("P05 weekly ISO Monday and monthly calendar rows clip the requested range",
              week[0]["bucket_start"] == "2025-02-24" and week[0]["from"] == DATES["from"]
              and month[0]["bucket_start"] == DATES["from"] and month[0]["to"] == DATES["to"])
    reads.extend((due, first_intro, second_intro, seen, links, assessed, days, forgotten, error_history,
                  attempt_rows, session_rows, report, week, month))
    lab.check("P05 allowlisted projections omit answer, response and raw evidence canaries",
              all("CANARY-UNRELEASED-" not in json.dumps(x) for x in reads))
    timezone_a = records(a, "get_my_profile")[0]["timezone"]
    timezone_b = records(b, "get_my_profile")[0]["timezone"]
    for token, zone in ((a, timezone_a), (b, timezone_b)):
        local = datetime.now(ZoneInfo(zone)).date()
        d = query(token, "get_due_reviews")
        today_scope = query(token, "get_recent_vocabulary", {"period": "today"})["filters"]
        yesterday_scope = query(token, "get_recent_vocabulary", {"period": "yesterday"})["filters"]
        assert d["filters"]["as_of"] == today_scope["from"] == local.isoformat()
        assert yesterday_scope["from"] == (local - timedelta(days=1)).isoformat()
    lab.check("P05 today and yesterday resolve in each learner's configured time zone", timezone_a != timezone_b)
    for expr in ("dst|noun|x", "vietnam and utc midnight with repeated local dates|noun|x"):
        frozen = records(a, "get_review_history", {"entry_keys": [expr]})
        if expr.startswith("dst") and frozen:
            lab.check("P05 reads both frozen DST offsets for the repeated local hour",
                      {r["utc_offset_seconds"] for r in frozen} == {-14400, -18000}
                      and {r["local_date"] for r in frozen} == {"2026-11-01"})
        elif frozen:
            lab.check("P05 reads frozen dates across UTC and Vietnam midnight even after profile changes",
                      {r["local_date"] for r in frozen} == {"2026-11-28", "2026-11-29"})
    return f


def check_pagination(a, b, owner, filters):
    op = "get_due_reviews"
    seen, cursor = [], None
    while True:
        page = query(a, op, filters, limit=2, **({"cursor": cursor} if cursor else {}))
        assert page["status"] == "OK" and page["has_more"] == bool(page["next_cursor"]), page
        seen.extend((r["next_review_date"], r["entry_key"]) for r in page["records"])
        if not page["has_more"]:
            break
        cursor = page["next_cursor"]
    lab.check("P05 keyset traverses duplicate due dates without omission, duplication or order drift",
              len(seen) == len(set(seen)) == page["total_matching"] and seen == sorted(seen))
    first = query(a, op, filters, limit=1)
    cursor = first["next_cursor"]
    assert cursor
    assert query(a, op, filters, limit=1) == first
    for label, token, operation, scope, c in (
        ("tampered cursor", a, op, filters, ("B" if cursor[0] == "A" else "A") + cursor[1:]),
        ("foreign owner cursor", b, op, filters, cursor),
        ("wrong operation cursor", a, "get_my_sessions", {}, cursor),
        ("changed filter cursor", a, op, {"as_of": "2025-03-03"}, cursor),
    ):
        lab.check("P05 denies " + label, query(token, operation, scope, limit=1, cursor=c)["code"] == "INVALID_CURSOR")
    lab.check("P05 denies changed cursor limit", query(a, op, filters, limit=2, cursor=cursor)["code"] == "INVALID_CURSOR")
    install = lab.sql("select installation_id from ielts_p05_private.installation")
    lab.sql("update ielts_p05_private.installation set installation_id=gen_random_uuid()")
    lab.check("P05 denies a cursor under a different installation identity even with the same signing key",
              query(a, op, filters, limit=1, cursor=cursor)["code"] == "INVALID_CURSOR")
    lab.sql(f"update ielts_p05_private.installation set installation_id='{install}'")
    body, _ = cursor.split(".")
    doc = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
    unsupported = lab.b64(json.dumps(doc | {"v": "p05-cursor-v2"}).encode())
    encoded = lab.sql(f"""select ielts_p05_private.token_encode(
      extensions.hmac(ielts_p05_private.token_decode('{unsupported}'),cursor_key,'sha256'))
      from ielts_p05_private.installation""")
    lab.check("P05 denies unsupported authenticated cursor contracts",
              query(a, op, filters, limit=1, cursor=unsupported + "." + encoded)["code"] == "INVALID_CURSOR")
    for token, limit, large in ((a, 101, True), (a, 51, False), (b, 51, True)):
        assert query(token, op, filters, limit=limit, large_page=large)["code"] == "LIMIT_EXCEEDED"
    assert direct(a, document("get_my_profile") | {"oversized": "x" * 33000})[1]["code"] == "INVALID_REQUEST"
    assert query(a, op, filters)["limit"] == 10
    lab.check("P05 page defaults and explicit permitted override are enforced",
              query(a, op, filters, limit=100, large_page=True)["limit"] == 100)
    assert query(a, "get_review_history", {"entry_keys": [f"p05-{i}|noun|x" for i in range(21)]})["code"] == "INVALID_ENTRY_KEYS"
    assert query(a, "get_progress_summary", {"from": "2024-01-01", "to": "2026-01-01"})["code"] == "INVALID_DATE_WINDOW"
    assert query(a, "get_progress_summary", {"from": "2025-01-01", "to": "2025-05-01", "grain": "day"})["code"] == "INVALID_DATE_WINDOW"
    lab.check("P05 array, date and bucket bounds enforced in direct RPC", True)

    # Use the existing authorized P03 transaction as the runtime role on a distinct connection.
    # Keep its completed mutation uncommitted while an ordinary HTTP reader runs.
    at = DAY + timedelta(seconds=22)
    new_session, _ = srs.open_session(owner, a, srs.revision(owner), at - timedelta(seconds=1))
    payload = srs.intro_payload("P05 concurrent")
    event = srs.event("ITEM_INTRODUCED", srs.revision(owner), payload, new_session, at - timedelta(seconds=1),
                      source=lab.source)
    # Due tomorrow from the event date, used as a fixed count cutoff for both reads.
    cutoff = {"as_of": "2025-03-03"}
    before = query(a, op, cutoff, limit=1)
    write = srs.batch(event)
    srs.attest(owner, event, event["event_id"])
    lab.approve(owner, write)
    token_payload = a.split(".")[1]
    claims = base64.urlsafe_b64decode(token_payload + "=" * (-len(token_payload) % 4)).decode()
    with subprocess.Popen(lab.psql, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, bufsize=1) as conn:
        conn.stdin.write("begin; set local role authenticated;\n"
                         f"set local request.jwt.claims = {lab.sql_value(claims)};\n"
                         f"select ielts_p03_api.submit_learning_events({lab.sql_value(json.dumps(write))})->>'status';\n")
        conn.stdin.flush()
        assert conn.stdout.readline().strip() == "COMMITTED"
        try:
            while_uncommitted = query(a, op, cutoff, limit=1)
            lab.check("P05 concurrent uncommitted write does not split revision, counts or rows",
                      while_uncommitted == before)
        finally:
            conn.stdin.write("commit;\n")
            conn.stdin.close()
        assert conn.wait(timeout=10) == 0
    stale = query(a, op, cutoff, limit=1, cursor=before["next_cursor"])
    fresh = query(a, op, cutoff, limit=1)
    lab.check("P05 committed concurrent write invalidates cursor and explicit refresh reflects the whole mutation",
              stale["code"] == "STALE_CURSOR" and stale["refresh_required"] and stale["revision"] == fresh["revision"]
              and fresh["revision"] == before["revision"] + 1 and fresh["total_matching"] == before["total_matching"] + 1)


def check_nullable_keys(token, owner, session):
    # Exercise the physical nullable fields without introducing a legacy event or retaining altered state.
    fetched = records(token, "get_attempt_history", {"session_id": session})
    attempt, local_date = fetched[0]["attempt_id"], fetched[0]["local_date"]
    key = "p05 unscheduled|noun|x"
    lab.sql(f"""
      update learner_private.practice_attempts set local_date=null where learner_id='{owner}' and attempt_id='{attempt}';
      insert into learner_private.vocabulary_state (learner_id,entry_key,policy_version,revision)
      values ('{owner}','{key}','srs-v1-draft',1);
    """)
    try:
        scope = {"session_id": session}
        first = query(token, "get_attempt_history", scope, limit=1)
        second = query(token, "get_attempt_history", scope, limit=1, cursor=first["next_cursor"])
        lab.check("P05 nullable ordering resumes from known date to unknown date by UUID",
                  first["records"][0]["local_date"] == local_date and second["records"][0]["local_date"] is None
                  and second["records"][0]["attempt_id"] == attempt and not second["has_more"])
        state = records(token, "get_item_state", {"entry_keys": [key]})[0]["srs"]
        lab.check("P05 unknown legacy schedule remains unknown and out of the due queue",
                  not state["supported_schedule"] and state["next_review_date"] is None and state["review_count"] is None
                  and key not in {r["entry_key"] for r in records(token, "get_due_reviews", {"as_of": NEXT_DAY})})
    finally:
        lab.sql(f"""
          update learner_private.practice_attempts set local_date='{local_date}'
          where learner_id='{owner}' and attempt_id='{attempt}';
          delete from learner_private.vocabulary_state where learner_id='{owner}' and entry_key='{key}';
        """)


def main():
    a, owner_a = lab.token_for("A")
    b, owner_b = lab.token_for("B")
    # The inherited P04 civil-time tests temporarily provision UTC for the first learner.
    # Reset the disposable profile for this fixture and leave all frozen observations untouched.
    lab.sql(f"update learner_private.learner_profiles set timezone='{srs.ZONE}' where learner_id='{owner_a}'")
    for _ in range(40):
        try:
            status, _ = direct(a, document("get_my_profile"))
        except OSError:
            time.sleep(.25)
        else:
            if status == 200:
                break
            time.sleep(.25)
    lab.check("P05 retrieves scoped profile without save consent",
              records(a, "get_my_profile")[0]["timezone"] == "Asia/Ho_Chi_Minh"
              and lab.sql(f"select not save_consent from learner_private.learner_profiles where learner_id='{owner_a}'") == "t")
    session, second, group, introduced, receipt = canonical_fixture(a, owner_a)
    check_denials(a, b, owner_a, owner_b, session, receipt, "p05 alpha|noun|x")
    before = history_hash()
    filters = check_queries(a, b, session, second, group, introduced, receipt)
    check_nullable_keys(a, owner_a, session)
    lab.check("P05 reads leave revisions, ledger and projection hashes unchanged", history_hash() == before)
    check_pagination(a, b, owner_a, filters)
    logs = subprocess.run(lab.compose + ["logs", "--no-color"], capture_output=True,
                          check=True, timeout=10).stdout
    lab.check("P05 service logs omit credential and private answer fixtures",
              all(value.encode() not in logs for value in [*lab.sensitive, "CANARY-UNRELEASED-"]))


if __name__ == "__main__":
    main()
