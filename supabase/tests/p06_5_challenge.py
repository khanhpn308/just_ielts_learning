"""Independent P06.5 R3 concurrency, lock-ordering, reconciliation-authority, and lifecycle challenge."""
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo

import p03_http as lab
from consent import Settings, clock, scope_for
from corpus import Corpus
from evidence import PIN, ROOT, Catalog, Rejected
from p06_3_evidence import call, event_id, proposal, uid
from p06_4_consent import (
    CLIENT,
    OPENING,
    RESOURCE,
    enroll,
    literal,
    request,
    setup,
    sql_runtime,
)
from p06_5_submission import chunk, execute, query, transaction
from planning import digest
from retrieval import Reader
from submission import DurableIngress, Submission


def open_session(ctx, session_id):
    adapter = ctx.interaction(session_id)
    pres = adapter.learner_action(uid(), "present")
    obs = adapter.learner_action(uid(), "encounter", exercise_id=pres["exercise_id"],
                                 introduction=ctx.intro_event_id)["observation"]
    rev = int(lab.state(ctx.owner).split(":")[0]) + 1
    payload = {"entry_key": ctx.catalog.key, "evidence_type": "authored-reencounter"}
    assert adapter.validate(obs["observation_id"], proposal(obs, "ITEM_REENCOUNTERED", payload, rev))["status"] == "VALIDATED"
    ref, chunks = ctx.plan(adapter, text="Save progress")
    assert chunks is not None
    state = ctx.client.resume(ref)
    assert state["checkpoint"]["status"] == "active" and state["fully_saved"]
    return session_id


class ChallengeContext:
    def __init__(self):
        self.bearer, self.owner = lab.token_for("A")
        self.foreign, self.foreign_owner = lab.token_for("B")
        self.installation = uid()
        self.catalog = Catalog()
        self.client = self.submission()
        existing_inst = lab.sql(
            f"select installation_id::text from ielts_p065_private.lab_owners where learner_id='{self.owner}'"
        )
        session_ids = [uid() for _ in range(11)]
        self.unopened = [uid() for _ in range(3)]
        if existing_inst:
            self.installation = existing_inst
            self.scope = scope_for(self.installation, RESOURCE, CLIENT, self.bearer)
            self.client = self.submission()
            ingress = lab.sql(
                f"select ingress::text from ielts_p063_private.contexts where owner_id='{self.owner}' limit 1"
            )
            for session in (*session_ids, *self.unopened):
                lab.sql(
                    f"insert into ielts_p063_private.contexts values "
                    f"('{ingress}','{self.installation}','{self.owner}','{session}','Asia/Ho_Chi_Minh');"
                )
            self.intro_event_id = lab.sql(
                f"select event_id::text from ielts_p063_private.attestations "
                f"where owner_id='{self.owner}' and record->>'scope'='LEXICAL_INTRODUCTION' limit 1"
            )
        else:
            intro_sess = uid()
            source = literal(self.catalog.source | {"learner_id": self.owner, "source_ref_id": uid()})
            lab.sql("insert into learner_private.source_refs select "
                    f"(jsonb_populate_record(null::learner_private.source_refs,{source})).*;")
            setup(self.owner, self.installation, (intro_sess, *session_ids, *self.unopened))
            enroll(self.owner, self.installation)
            lab.sql(f"insert into ielts_p065_private.lab_owners values ('{self.owner}','{self.installation}')")
            self.scope = scope_for(self.installation, RESOURCE, CLIENT, self.bearer)
            self.client = self.submission()
            a_intro = self.interaction(intro_sess)
            pres = a_intro.learner_action(uid(), "present")
            obs = a_intro.learner_action(uid(), "introduce", exercise_id=pres["exercise_id"])["observation"]
            rev = int(lab.state(self.owner).split(":")[0]) + 1
            assert a_intro.validate(obs["observation_id"], proposal(obs, "ITEM_INTRODUCED", self.catalog.introduction, rev))["status"] == "VALIDATED"
            self.intro_event_id = event_id(obs["observation_id"])
            ref_i, _ = self.plan(a_intro, text="Save progress")
            assert self.client.resume(ref_i)["fully_saved"]
        self.sessions = [open_session(self, sid) for sid in session_ids]
        self.settings = Settings(
            self.installation, RESOURCE, CLIENT, self.bearer,
            lambda *args: request(*args, label="SETTINGS"),
        )

    def submission(self, *, bearer=None, transport=execute):
        return Submission(self.installation, RESOURCE, CLIENT, bearer or self.bearer, transport)

    def interaction(self, session, *, client=None, transport=execute):
        sub = self.submission(transport=transport) if transport is not execute else self.client
        adapter = DurableIngress(
            self.installation, session, self.bearer, lambda *args: call("A", *args),
            self.catalog, Reader(lambda *_: None), Corpus(ROOT, PIN, private_projection=True),
            resource=RESOURCE, client=CLIENT, request=request, opening_checkpoint=OPENING,
            submission=sub,
        )
        adapter.learner_action(uid(), "open")
        return adapter

    def plan(self, adapter, action=None, *, text="End the session", automatic=False):
        if action is None:
            action = uid()
            adapter.learner_action(action, "message", text=text)
        preview = adapter.prepare_save(action, automatic=automatic)
        if not preview.get("manifest"):
            return preview, None
        grant = adapter.confirm(uid(), preview["proposal_digest"], approved=True)
        reference = {
            "session_id": preview["session_id"],
            "manifest_id": grant["manifest_id"],
            "manifest_digest": grant["manifest_digest"],
        }
        return reference, preview["manifest"]["batches"]


def challenge_a_activity_before_manifest(c):
    """11A: Activity begins before any manifest exists; Client B attempts closure; submit loses DB."""
    session = c.sessions[0]
    client_a = c.interaction(session)
    client_b = c.interaction(session)

    reading = client_a.learner_action(uid(), "begin_reading")
    lab.check("11A durable activity row exists immediately after presentation before any manifest",
              lab.sql("select count(*), state from ielts_p065_private.session_activities "
                      f"where session_id='{session}' and state not in ('ACCOUNTED','QUALIFIED_DEFERRED','REJECTED') "
                      "group by state") == "1|PRESENTED")

    act_b = uid()
    client_b.learner_action(act_b, "message", text="End the session")
    prep_b = client_b.prepare_save(act_b)
    lab.check("11A concurrent Client B preparation fails closed while Client A activity is active",
              prep_b["status"] == "PENDING"
              and prep_b["reason"] == "ACTIVITY_RECONCILIATION_REQUIRED"
              and prep_b["manifest"] is None)

    def fail_both(scope, operation, body):
        if operation in ("activity", "observe"):
            raise OSError("database unavailable during submission")
        return execute(scope, operation, body)

    client_a.submission = c.submission(transport=fail_both)
    failed_sub_id = uid()
    sub_res = client_a.learner_action(failed_sub_id, "submit", text="11A response",
                                      exercise_id=reading["exercise_id"])
    lab.check("11A offline submit fails closed without losing durable activity protection",
              sub_res == {"status": "PENDING", "code": "ACTIVITY_NOT_DURABLE"}
              and lab.sql(f"select count(*) from ielts_p065_private.observed "
                          f"where session_id='{session}' and observation_id='{failed_sub_id}'") == "0")

    # Immediate restart: fresh client without retrying Client A work still sees activity unresolved.
    fresh_b = c.interaction(session)
    act_b2 = uid()
    fresh_b.learner_action(act_b2, "message", text="End the session")
    prep_after = fresh_b.prepare_save(act_b2)
    # Also test direct authorize RPC bypass attempt without snapshot binding.
    bypass = c.client.call("authorize", {
        "session_id": session, "grant_id": uid(), "manifest": {}, "opening": fresh_b._opening,
        "action": {"id": act_b2, "kind": "session_end", **clock(ZoneInfo("Asia/Ho_Chi_Minh"))},
        "confirmation": {"id": uid(), "decision": "approved", "proposal_digest": "0" * 64},
    })
    lab.check("11A restarted Client B cannot prepare or close incomplete session work",
              prep_after["status"] == "PENDING"
              and prep_after["reason"] == "ACTIVITY_RECONCILIATION_REQUIRED"
              and bypass["status"] in {"REJECTED", "NOT_SAVED", "PENDING"}
              and lab.sql(f"select status from learner_private.study_sessions where session_id='{session}'") == "active")

    # Separate session: crash/restart right after begin_reading without even attempting submit or leave.
    crash_session = c.sessions[1]
    crashing = c.interaction(crash_session)
    crashing.learner_action(uid(), "begin_reading")
    fresh_c = c.interaction(crash_session)
    act_c = uid()
    fresh_c.learner_action(act_c, "message", text="End the session")
    blocked_c = fresh_c.prepare_save(act_c)
    lab.check("11A immediate restart right after begin_reading still blocks closure",
              blocked_c["status"] == "PENDING" and blocked_c["reason"] == "ACTIVITY_RECONCILIATION_REQUIRED")


def challenge_b_manifest_before_activity(c):
    """11B: Preserve R2 scenario where manifest exists before new learning activity + observe failure."""
    session = c.sessions[2]
    adapter = c.interaction(session)
    ref, chunks = c.plan(adapter)
    assert chunks is not None
    reading = adapter.learner_action(uid(), "begin_reading")

    def fail_observe(scope, operation, body):
        if operation == "observe":
            raise OSError("pre-commit observe failure")
        return execute(scope, operation, body)

    adapter.submission = c.submission(transport=fail_observe)
    failed = adapter.learner_action(uid(), "submit", text="11B pre-commit failure",
                                    exercise_id=reading["exercise_id"])
    # Calling leave on an exercise with CAPTURE_PENDING must NOT clear the pending submission!
    left = adapter.learner_action(uid(), "leave", exercise_id=reading["exercise_id"])
    restarted = c.submission()
    resumed = restarted.resume(ref)
    lab.check("11B leave after failed observe never erases CAPTURE_PENDING and restart blocks closure",
              failed == {"status": "PENDING", "code": "CAPTURE_NOT_DURABLE"}
              and left["status"] == "EXERCISE_LEFT"
              and lab.sql("select state from ielts_p065_private.session_activities "
                          f"where session_id='{session}' and kind='submit'") == "CAPTURE_PENDING"
              and resumed["status"] == "PENDING"
              and resumed["code"] == "ACTIVITY_RECONCILIATION_REQUIRED"
              and resumed["checkpoint"]["status"] == "active")


def challenge_c_authorization_races(c):
    """11C: Races between preparation, confirmation, registration, execution, and activity."""
    # Race 1: Activity appears AFTER plan preparation and BEFORE confirmation.
    s_prep = c.sessions[3]
    writer = c.interaction(s_prep)
    racer = c.interaction(s_prep)
    act = uid()
    writer.learner_action(act, "message", text="End the session")
    preview = writer.prepare_save(act)
    assert preview.get("manifest") is not None
    racer.learner_action(uid(), "begin_reading")
    conf_race = writer.confirm(uid(), preview["proposal_digest"], approved=True)
    lab.check("11C activity between plan preparation and confirmation blocks stale grant issuance",
              conf_race["status"] == "PENDING" and conf_race["code"] == "ACTIVITY_STATE_CHANGED"
              and lab.sql("select count(*) from ielts_p065_private.manifests m "
                          "join ielts_p064_private.grants g on (m.learner_id,m.manifest_id)=(g.learner_id,g.grant_id) "
                          f"where m.session_id='{s_prep}' and g.manifest->>'mode'='session_end'") == "0")

    # Race 2a & 2b: Controlled lock ordering between activity and manifest authorization.
    s_lock = c.sessions[4]
    a_lock = c.interaction(s_lock)
    act2 = uid()
    a_lock.learner_action(act2, "message", text="End the session")
    preview2 = a_lock.prepare_save(act2)
    manifest2 = preview2["manifest"]
    grant_id2 = str(uuid5(UUID(conf_id2 := uid()), "p06-4-grant-v1:" + preview2["proposal_digest"]))
    snap_meta = execute(c.scope, "list", {"session_id": s_lock})
    auth_body = {
        "session_id": s_lock,
        "grant_id": grant_id2,
        "manifest": manifest2,
        "opening": a_lock._opening,
        "action": {
            "id": manifest2["action_id"], "kind": "session_end",
            **{f: manifest2["batches"][0]["document"]["events"][0][f]
               for f in ("observed_at", "local_date", "timezone", "utc_offset_seconds")},
        },
        "confirmation": {"id": conf_id2, "decision": "approved", "proposal_digest": preview2["proposal_digest"]},
        "expected_activity_revision": snap_meta["activity_revision"],
        "expected_activity_digest": snap_meta["activity_digest"],
    }

    # Lock ordering A: activity holds profile lock, commits first; concurrent authorize waits and sees ACTIVITY_STATE_CHANGED.
    race_act = {"session_id": s_lock, "id": uid(), "kind": "begin_reading", "exercise_id": uid()}
    with transaction("SAVE", "begin; " + query(c.scope, "activity", race_act)) as conn:
        assert json.loads(conn.stdout.readline())["status"] == "OK"
        with ThreadPoolExecutor(max_workers=1) as pool:
            fut = pool.submit(execute, c.scope, "authorize", auth_body)
            conn.stdin.write("commit;\n")
            conn.stdin.flush()
            auth_res = fut.result()
    lab.check("11C lock ordering activity-first causes waiting authorize to detect state change",
              auth_res["status"] == "PENDING" and auth_res["code"] == "ACTIVITY_STATE_CHANGED")

    # Lock ordering B: close transaction holds lock first vs activity; OR activity holds lock first vs close!
    s_close1 = c.sessions[5]
    c_close1 = c.interaction(s_close1)
    ref_c1, chunks_c1 = c.plan(c_close1)
    with transaction("SAVE", "begin; " + query(c.scope, "execute", chunk(ref_c1, chunks_c1, 0))) as conn:
        exec_res = json.loads(conn.stdout.readline())
        assert exec_res["status"] == "COMMITTED"
        with ThreadPoolExecutor(max_workers=1) as pool:
            fut = pool.submit(execute, c.scope, "activity", {
                "session_id": s_close1, "id": uid(), "kind": "begin_reading", "exercise_id": uid(),
            })
            conn.stdin.write("commit;\n")
            conn.stdin.flush()
            act_after_close = fut.result()
    lab.check("11C lock ordering close-first rejects concurrent waiting activity as DENIED",
              act_after_close["status"] == "DENIED"
              and lab.sql(f"select status from learner_private.study_sessions where session_id='{s_close1}'") == "closed")

    s_close2 = c.sessions[6]
    c_close2 = c.interaction(s_close2)
    ref_c2, chunks_c2 = c.plan(c_close2)
    with transaction("SAVE", "begin; " + query(c.scope, "activity", {
        "session_id": s_close2, "id": uid(), "kind": "begin_reading", "exercise_id": uid(),
    })) as conn:
        assert json.loads(conn.stdout.readline())["status"] == "OK"
        with ThreadPoolExecutor(max_workers=1) as pool:
            fut = pool.submit(execute, c.scope, "execute", chunk(ref_c2, chunks_c2, 0))
            conn.stdin.write("commit;\n")
            conn.stdin.flush()
            close_after_act = fut.result()
    lab.check("11C lock ordering activity-first blocks concurrent final close transaction",
              close_after_act["status"] == "PENDING"
              and close_after_act["code"] == "ACTIVITY_RECONCILIATION_REQUIRED"
              and lab.sql(f"select status from learner_private.study_sessions where session_id='{s_close2}'") == "active")


def challenge_d_reconciliation_authority(c):
    """11D & 10: Every unauthorized reconciliation, bare UUID, forgery, replay, and direct RPC denial."""
    session = c.sessions[2]  # Has pending CAPTURE_PENDING from 11B + manifest ref
    adapter = c.interaction(session)
    list_meta = execute(c.scope, "list", {"session_id": session})
    ref_row = list_meta["manifests"][0]
    ref = {"session_id": session, "manifest_id": ref_row["manifest_id"], "manifest_digest": ref_row["manifest_digest"]}

    # Bare UUID attempts on reconcile, reconcile_activity, stop.
    bare_rec = execute(c.scope, "reconcile", ref | {"action_id": uid()})
    bare_stop = execute(c.scope, "stop", {"session_id": session, "action_id": uid()})
    bare_act = execute(c.scope, "reconcile_activity", {"session_id": session, "action_id": uid()})
    lab.check("11D bare action UUID rejected on reconcile, reconcile_activity, and stop",
              bare_rec["code"] == "INVALID_REQUEST"
              and bare_stop["code"] == "INVALID_REQUEST"
              and bare_act["code"] == "INVALID_REQUEST")

    # Prepare valid activity reconciliation preview to tamper cleanly against DB rules.
    rec_act_id = uid()
    preview = adapter.prepare_activity_reconciliation(rec_act_id, "defer", "LEARNER_CONFIRMED_DEFER")
    assert preview["status"] == "CONFIRMATION_REQUIRED", preview
    prop = preview["proposal"]
    p_digest = preview["proposal_digest"]
    act_ctx = {"id": rec_act_id, "kind": "reconcile_activity", **clock(ZoneInfo("Asia/Ho_Chi_Minh"))}
    valid_conf = {"id": uid(), "decision": "approved", "proposal_digest": p_digest}

    # 1. Wrong proposal digest / fabricated confirmation / unapproved decision.
    bad_digest = execute(c.scope, "reconcile_activity", {
        "session_id": session, "action": act_ctx, "proposal": prop,
        "confirmation": valid_conf | {"proposal_digest": "0" * 64},
    })
    bad_decision = execute(c.scope, "reconcile_activity", {
        "session_id": session, "action": act_ctx, "proposal": prop,
        "confirmation": valid_conf | {"decision": "rejected"},
    })
    # 2. Wrong learner, session, installation.
    wrong_owner = c.submission(bearer=c.foreign).reconcile_activity(session, act_ctx, valid_conf, prop)
    wrong_inst = execute(c.scope | {"installation_id": uid()}, "reconcile_activity", {
        "session_id": session, "action": act_ctx, "confirmation": valid_conf, "proposal": prop,
    })
    wrong_session = execute(c.scope, "reconcile_activity", {
        "session_id": c.sessions[0], "action": act_ctx, "confirmation": valid_conf, "proposal": prop,
    })
    # 3. Changed disposition & wrong activity set with recomputed digest.
    prop_changed_disp = prop | {"disposition": "recover"}
    bad_recover = execute(c.scope, "reconcile_activity", {
        "session_id": session, "action": act_ctx, "proposal": prop_changed_disp,
        "confirmation": {"id": uid(), "decision": "approved", "proposal_digest": digest(prop_changed_disp)},
    })
    prop_wrong_set = prop | {"activity_ids": [uid()]}
    wrong_set = execute(c.scope, "reconcile_activity", {
        "session_id": session, "action": act_ctx, "proposal": prop_wrong_set,
        "confirmation": {"id": uid(), "decision": "approved", "proposal_digest": digest(prop_wrong_set)},
    })
    # 4. Stale owner/session/activity revision.
    prop_stale_rev = prop | {"expected_activity_revision": max(0, prop["expected_activity_revision"] - 1)}
    stale_rev = execute(c.scope, "reconcile_activity", {
        "session_id": session, "action": act_ctx, "proposal": prop_stale_rev,
        "confirmation": {"id": uid(), "decision": "approved", "proposal_digest": digest(prop_stale_rev)},
    })
    # 5. Expired confirmation.
    past = (datetime.now(UTC) - timedelta(seconds=10)).isoformat().replace("+00:00", "Z")
    prop_expired = prop | {"expires_at": past}
    expired_conf = execute(c.scope, "reconcile_activity", {
        "session_id": session, "action": act_ctx, "proposal": prop_expired,
        "confirmation": {"id": uid(), "decision": "approved", "proposal_digest": digest(prop_expired)},
    })
    lab.check("11D forged, foreign, mismatched, stale, and expired reconciliations all fail closed",
              bad_digest["code"] == "CONFIRMATION_MISMATCH"
              and bad_decision["code"] == "CONFIRMATION_REQUIRED"
              and wrong_owner["status"] == "DENIED"
              and wrong_inst["status"] == "DENIED"
              and wrong_session["code"] == "SCOPE_MISMATCH"
              and bad_recover["code"] == "OBSERVATION_NOT_COMMITTED"
              and wrong_set["code"] == "ACTIVITY_SET_MISMATCH"
              and stale_rev["code"] == "STATE_REVISION_CHANGED"
              and expired_conf["code"] == "CONFIRMATION_EXPIRED")

    # 6. Execute legitimate confirm once -> replay exact returns OK, replay with changed payload rejects!
    accepted_act = dict(adapter._reconcile_preview[1])
    accepted_prop = dict(adapter._reconcile_preview[2])
    accepted_conf = {"id": valid_conf["id"], "decision": "approved", "proposal_digest": p_digest}
    accepted = adapter.confirm_activity_reconciliation(valid_conf["id"], p_digest, approved=True)
    replayed_same = execute(c.scope, "reconcile_activity", {
        "session_id": session, "action": accepted_act, "confirmation": accepted_conf, "proposal": accepted_prop,
    })
    prop_different = accepted_prop | {"disposition": "continue"}
    replayed_diff = execute(c.scope, "reconcile_activity", {
        "session_id": session, "action": accepted_act, "proposal": prop_different,
        "confirmation": accepted_conf | {"proposal_digest": digest(prop_different)},
    })
    # Direct SQL DDL/UPDATE/DELETE checks against new R3 tables.
    direct_upd = sql_runtime("SAVE", f"update ielts_p065_private.session_activities set state='ACCOUNTED' where session_id='{session}';")
    direct_del = sql_runtime("SAVE", f"delete from ielts_p065_private.activity_dispositions where session_id='{session}';")
    lab.check("11D confirmation replay with changed payload rejected and direct SQL mutations denied",
              accepted["status"] == "OK"
              and replayed_same["status"] == "OK"
              and replayed_diff["code"] == "CONFIRMATION_ALREADY_USED"
              and direct_upd.returncode != 0 and direct_del.returncode != 0)


def challenge_e_f_g_lifecycle_recovery_privacy(c):
    """11E, 11F, 11G: Recover, retry, continue, defer, valid-not-deferrable, leave-without-submit, manual/pause, crash."""
    # E1: Recover uncertain committed capture (`drop_observe` committed in DB, response lost).
    s_rec = c.sessions[7]
    a_rec = c.interaction(s_rec)
    pres = a_rec.learner_action(uid(), "present")
    dropped = True

    def drop_observe_once(scope, operation, body):
        nonlocal dropped
        res = execute(scope, operation, body)
        if operation == "observe" and dropped:
            dropped = False
            raise TimeoutError("lost response after observe commit")
        return res

    a_rec.submission = c.submission(transport=drop_observe_once)
    intro_id = uid()
    pend_drop = a_rec.learner_action(intro_id, "encounter", exercise_id=pres["exercise_id"],
                                     introduction=c.intro_event_id)
    a_rec.submission = c.client
    # Before retrying, inspect DB pending_activities via snapshot & execute legitimate RECOVER!
    snap_rec = execute(c.scope, "snapshot", {"session_id": s_rec})
    rec_act_meta = next(r for r in snap_rec["pending_activities"] if r["action_id"] == intro_id)
    p_rec = a_rec.prepare_activity_reconciliation(uid(), "recover", "RECOVER_COMMITTED_OBSERVATION",
                                                activity_ids=[rec_act_meta["activity_id"]])
    recovered = a_rec.confirm_activity_reconciliation(uid(), p_rec["proposal_digest"], approved=True)
    # Exact retry in-process preserves original timestamp and validates cleanly!
    retried = a_rec.learner_action(intro_id, "encounter", exercise_id=pres["exercise_id"],
                                   introduction=c.intro_event_id)["observation"]
    shape = proposal(retried, "ITEM_REENCOUNTERED",
                     {"entry_key": c.catalog.key, "evidence_type": "authored-reencounter"},
                     int(lab.state(c.owner).split(":")[0]))
    assert a_rec.validate(intro_id, shape)["status"] == "VALIDATED"

    # Attempting to DEFER eligible VALIDATED evidence must be REJECTED!
    snap_val = execute(c.scope, "snapshot", {"session_id": s_rec})
    val_prop = {
        "version": "p06-5-activity-reconciliation-v1",
        "owner_id": c.scope["owner_id"], "installation_id": c.scope["installation_id"],
        "resource": c.scope["resource"], "client": c.scope["client"],
        "auth_session_id": c.scope["auth_session_id"], "session_id": s_rec,
        "action_id": (val_aid := uid()),
        "expected_owner_revision": snap_val["owner_revision"],
        "expected_session_revision": snap_val["checkpoint"]["revision"],
        "expected_activity_revision": snap_val["activity_revision"],
        "expected_activity_digest": snap_val["activity_digest"],
        "activity_ids": [intro_id], "observation_ids": [intro_id],
        "disposition": "defer", "reason": "ILLEGAL_VALID_DISCARD",
        "expires_at": (datetime.now(UTC) + timedelta(seconds=300)).isoformat().replace("+00:00", "Z"),
    }
    val_action = {"id": val_aid, "kind": "reconcile_activity", **clock(ZoneInfo("Asia/Ho_Chi_Minh"))}
    defer_valid = execute(c.scope, "reconcile_activity", {
        "session_id": s_rec, "action": val_action, "proposal": val_prop,
        "confirmation": {"id": uid(), "decision": "approved", "proposal_digest": digest(val_prop)},
    })
    lab.check("11E recover confirms durable capture and valid savable evidence cannot be deferred",
              pend_drop == {"status": "PENDING", "code": "CAPTURE_NOT_DURABLE"}
              and rec_act_meta["observed_in_db"] is True
              and recovered["status"] == "OK" and recovered["disposition"] == "recover"
              and defer_valid["code"] == "ELIGIBLE_EVIDENCE_NOT_DEFERRABLE")

    # Manual Save leaves session active; Pause and Save transitions to paused; Session-end closes.
    m_ref, m_chunks = c.plan(a_rec, text="Save progress")
    assert m_chunks is not None, f"manual plan failed: {m_ref}"
    m_res = c.client.resume(m_ref)
    assert "checkpoint" in m_res, f"manual resume missing checkpoint: {m_res}"
    p_ref, p_chunks = c.plan(a_rec, text="Pause the session and save progress")
    assert p_chunks is not None, f"pause plan failed: {p_ref}"
    p_res = c.client.resume(p_ref)
    assert "checkpoint" in p_res, f"pause resume missing checkpoint: {p_res}"
    e_ref, e_chunks = c.plan(a_rec, text="End the session")
    assert e_chunks is not None, f"end plan failed: {e_ref}"
    e_res = c.client.resume(e_ref)
    lab.check("11F Manual Save, Pause-and-Save, and final Session-end compose cleanly after recovery",
              m_res["checkpoint"]["status"] == "active" and m_res["fully_saved"]
              and p_res["checkpoint"]["status"] == "paused" and p_res["fully_saved"]
              and e_res["status"] == "CLOSED_VERIFIED" and e_res["checkpoint"]["status"] == "closed")

    # E2: Retry disposition on genuinely uncommitted CAPTURE_PENDING + unsupported evidence stays pending.
    s_retry = c.sessions[10]
    a_retry = c.interaction(s_retry)
    r_retry = a_retry.learner_action(uid(), "begin_reading")

    def fail_obs_retry(scope, operation, body):
        if operation == "observe":
            raise OSError("pre-commit observe failure")
        return execute(scope, operation, body)

    a_retry.submission = c.submission(transport=fail_obs_retry)
    retry_obs_id = uid()
    a_retry.learner_action(retry_obs_id, "submit", text="Retry response", exercise_id=r_retry["exercise_id"])
    a_retry.submission = c.client
    p_ret = a_retry.prepare_activity_reconciliation(uid(), "retry", "LEARNER_RETRY_CAPTURE",
                                                    activity_ids=[retry_obs_id])
    confirmed_retry = a_retry.confirm_activity_reconciliation(uid(), p_ret["proposal_digest"], approved=True)
    retried_submit = a_retry.learner_action(retry_obs_id, "submit", text="Retry response",
                                            exercise_id=r_retry["exercise_id"])
    a_retry.learner_action(uid(), "leave", exercise_id=r_retry["exercise_id"])
    snap_unsupp = execute(c.scope, "snapshot", {"session_id": s_retry})
    lab.check("11E retry disposition preserves uncommitted attempt for exact retry and keeps unattested work pending",
              confirmed_retry["status"] == "OK" and confirmed_retry["disposition"] == "retry"
              and retried_submit["status"] == "OBSERVED"
              and snap_unsupp["status"] == "PENDING"
              and snap_unsupp["reason"] == "REQUIRED_EVIDENCE_PENDING")
    p_def_unsupp = a_retry.prepare_activity_reconciliation(uid(), "defer", "LEARNER_DEFERRED_READING")
    assert a_retry.confirm_activity_reconciliation(uid(), p_def_unsupp["proposal_digest"], approved=True)["status"] == "OK"

    # F: Leave unfinished exercise WITHOUT submitted answer -> allowed to plan & close!
    s_leave = c.sessions[8]
    a_leave = c.interaction(s_leave)
    r_leave = a_leave.learner_action(uid(), "begin_reading")
    a_leave.learner_action(uid(), "leave", exercise_id=r_leave["exercise_id"])
    ref_l, _ = c.plan(a_leave)
    closed_l = c.client.resume(ref_l)
    lab.check("11F leaving an unsubmitted exercise allows valid explicit session closure",
              closed_l["status"] == "CLOSED_VERIFIED")

    # G: Lost coordination response on activity, changed-kind retry rejection, and stop preserves pending work!
    s_coord = c.sessions[9]
    a_coord = c.interaction(s_coord)
    drop_coord = True

    def drop_activity_once(scope, operation, body):
        nonlocal drop_coord
        res = execute(scope, operation, body)
        if operation == "activity" and drop_coord:
            drop_coord = False
            raise TimeoutError("activity response lost after commit")
        return res

    a_coord.submission = c.submission(transport=drop_activity_once)
    act_coord_id = uid()
    res_drop_act = a_coord.learner_action(act_coord_id, "begin_reading")
    a_coord.submission = c.client
    # Retry with CHANGED kind on same action_id -> DENIED / Rejected!
    try:
        a_coord.learner_action(act_coord_id, "present")
    except Rejected as error:
        changed_kind_rejected = error.result["status"] == "DENIED"
    else:
        changed_kind_rejected = False
    # Exact retry with SAME action_id binds identical deterministic exercise_id!
    res_retry_act = a_coord.learner_action(act_coord_id, "begin_reading")
    lab.check("11G lost activity coordination fails closed, rejects changed kind, and retries deterministically",
              res_drop_act == {"status": "PENDING", "code": "ACTIVITY_NOT_DURABLE"}
              and changed_kind_rejected
              and res_retry_act["status"] == "AWAITING_RESPONSE"
              and res_retry_act["exercise_id"] == str(uuid5(UUID(act_coord_id), "p06-5-exercise:begin_reading")))

    # G/8: Stop (End without save) on active exercise leaves pending activity & refuses closure bypass!
    stopped_coord = a_coord.learner_action(uid(), "message", text="End the session without saving")
    assert stopped_coord["status"] == "END_WITHOUT_SAVE_PENDING"
    stopped_final = a_coord.learner_action(uid(), "leave", exercise_id=res_retry_act["exercise_id"])
    fresh_after_stop = c.interaction(s_coord)
    # Wait: leave closed the unsubmitted exercise; test stop WITH failed submit (`CAPTURE_PENDING`)!
    r2_coord = fresh_after_stop.learner_action(uid(), "begin_reading")

    def fail_obs_only(scope, operation, body):
        if operation == "observe":
            raise OSError("pre-commit fail")
        return execute(scope, operation, body)

    fresh_after_stop.submission = c.submission(transport=fail_obs_only)
    fresh_after_stop.learner_action(uid(), "submit", text="Private learner canary STOP-CHECK",
                                    exercise_id=r2_coord["exercise_id"])
    fresh_after_stop.submission = c.client
    fresh_after_stop.learner_action(uid(), "message", text="End the session without saving")
    stop_res = fresh_after_stop.learner_action(uid(), "leave", exercise_id=r2_coord["exercise_id"])
    # Opening a new interaction after STOP still cannot bypass CAPTURE_PENDING!
    post_stop = c.interaction(s_coord)
    post_stop.learner_action(act_ps := uid(), "message", text="End the session")
    prep_post_stop = post_stop.prepare_save(act_ps)
    lab.check("8 stop preserves unresolved CAPTURE_PENDING and cannot bypass future closure check",
              stopped_final["status"] == "ENDED_WITHOUT_SAVE"
              and stop_res["status"] == "ENDED_WITHOUT_SAVE"
              and stop_res["checkpoint"]["status"] == "active"
              and prep_post_stop["status"] == "PENDING"
              and prep_post_stop["reason"] == "ACTIVITY_RECONCILIATION_REQUIRED")

    # Defer cleanly after test so s_coord ends in clean operational state for clone replay.
    p_continue = post_stop.prepare_activity_reconciliation(uid(), "continue", "LEARNER_RESUMED_CHECK")
    c_ok = post_stop.confirm_activity_reconciliation(uid(), p_continue["proposal_digest"], approved=True)
    p_def = post_stop.prepare_activity_reconciliation(uid(), "defer", "LEARNER_DEFERRED_STOP_DRAFT")
    d_ok = post_stop.confirm_activity_reconciliation(uid(), p_def["proposal_digest"], approved=True)
    assert c_ok["status"] == "OK" and d_ok["status"] == "OK"

    # Privacy check: zero learner response text stored in activity tables or logs!
    act_dump = lab.sql(
        "select coalesce(string_agg(to_jsonb(a)::text,''),'') from ielts_p065_private.session_activities a;"
        "select coalesce(string_agg(to_jsonb(d)::text,''),'') from ielts_p065_private.activity_dispositions d;"
    )
    logs = subprocess.run(lab.compose + ["logs", "--no-color", "db", "auth", "rest"],
                          capture_output=True, text=True, check=True, timeout=10).stdout
    lab.check("11G no learner text leaks into activity tables or service logs",
              "Private learner canary STOP-CHECK" not in act_dump
              and "Private learner canary STOP-CHECK" not in logs)


def main():
    ctx = ChallengeContext()
    challenge_a_activity_before_manifest(ctx)
    challenge_b_manifest_before_activity(ctx)
    challenge_c_authorization_races(ctx)
    challenge_d_reconciliation_authority(ctx)
    challenge_e_f_g_lifecycle_recovery_privacy(ctx)


if __name__ == "__main__":
    main()
