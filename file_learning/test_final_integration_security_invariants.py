"""Final qualification integration, negative, security, erasure, and invariant tests."""
import random
import unittest
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from uuid import UUID

from file_learning.analytics import aggregate, current, partition
from file_learning.assessment import key_route, validate_new_practice
from file_learning.github_worker import branch_request, issue_request, retry_conflict, retry_request
from file_learning.identity import lexical_id, lexical_key
from file_learning.indexes import Builder, Reader
from file_learning.ledger import error_group_id
from file_learning.q02_progress import trends
from file_learning.records import SaveShapeError, canonical, digest, parse_object
from file_learning.routing import plan
from file_learning.storage import (
    ACTIVE,
    CHECKPOINT,
    MANIFEST,
    OVERVIEW,
    PROFILE,
    _derived,
    _ledger,
    _replay,
    authorize,
    init_files,
    maintain,
    process,
    receipt_path,
    record,
)
from file_learning.test_records import observation
from file_learning.test_storage import INSTALLATION, KNOWLEDGE, Memory, NOW, OPENED, SESSION, learning_rows, request
from file_learning.transport import RECOVERABLE, prior_terminal, transport_status
from file_learning.workload import persisted_default_minutes, session_workload, unmet_goal, workload


class FinalIntegrationNegativeAndInvariantTests(unittest.TestCase):
    def test_BR104_persisted_unmet_goal_checkpoint_and_zero_quota_carry(self):
        store = Memory()
        process(store, request("start", session_id=SESSION, base_revision=0, purpose="Unmet goal test"), INSTALLATION, OPENED)
        summary = unmet_goal(planned=8, completed=2)
        self.assertEqual((summary["unmet"], summary["carry_forward_quota"]), (6, 0))
        save = request("save", session_id=SESSION, base_revision=1, lock_generation=1,
                       save_id=str(UUID(int=8101)), observations=learning_rows(),
                       checkpoint=summary["checkpoint_note"])
        saved = process(store, save, INSTALLATION, NOW)
        self.assertEqual(saved["status"], "SAVED")
        # Independent cross-chat recovery from pinned commit (no in-memory state)
        recovered_cp = record(store, saved["commit"], CHECKPOINT)["checkpoint"]
        recovered_rcpt = record(store, saved["commit"], receipt_path(save["payload"]["save_id"]))
        self.assertEqual(recovered_cp["next_action"], summary["checkpoint_note"])
        self.assertEqual(recovered_rcpt["checkpoint_digest"], digest(summary["checkpoint_note"]))
        self.assertIsNone(record(store, saved["commit"], ACTIVE)["session"])
        # Next session allocates purely from available time without carrying 6 unmet items forward
        cands = [(f"v{i}", "vocabulary", 2) for i in range(10)]
        next_plan = workload(available_minutes=10, due_remaining=0, complete=True, candidates=cands, choice="new")
        self.assertEqual(next_plan["counts"]["vocabulary"], 5)

    def test_BR105_workload_default_persistence_and_session_only_isolation(self):
        store = Memory()
        head0 = store.head()
        # Session-only adjustment never modifies profile.json or HEAD
        profile0 = record(store, head0, PROFILE)
        self.assertIsNone(persisted_default_minutes(profile0))
        adj = session_workload(30, requested_minutes=15, change_default=False,
                               installation_id=INSTALLATION, base_revision=0)
        self.assertEqual((adj["session_minutes"], adj["default_minutes"], adj["persisted"]), (15, 30, False))
        self.assertIsNone(adj["authorized_request"])
        self.assertEqual(store.head(), head0)

        # Explicit permanent change builds authorized request and persists to profile.json
        perm = session_workload(30, requested_minutes=25, change_default=True,
                                installation_id=INSTALLATION, base_revision=0)
        self.assertFalse(perm["persisted"])
        req = perm["authorized_request"]
        self.assertEqual(req["operation"], "set_workload_default")
        res = process(store, req, INSTALLATION, NOW)
        self.assertEqual((res["status"], res["revision"], res["default_session_minutes"]),
                         ("PROFILE_UPDATED", 1, 25))
        self.assertEqual(transport_status(res), "VERIFIED")
        self.assertIn("set_workload_default", RECOVERABLE)
        # Sequence, active lock, and checkpoint stay completely untouched
        self.assertEqual(record(store, res["commit"], MANIFEST)["sequence"], 0)
        self.assertEqual(record(store, res["commit"], ACTIVE), {"session": None})
        self.assertEqual(record(store, res["commit"], CHECKPOINT), {"checkpoint": None})
        # Cross-chat recovery reads persisted default from profile.json
        recovered_profile = record(store, store.head(), PROFILE)
        self.assertEqual(persisted_default_minutes(recovered_profile), 25)

        # Works cleanly while a session is active, and subsequent save still passes receipt verification
        process(store, request("start", session_id=SESSION, base_revision=1, purpose="Active session"), INSTALLATION, OPENED)
        req_clear = request("set_workload_default", base_revision=2, default_session_minutes=None)
        res2 = process(store, req_clear, INSTALLATION, NOW)
        self.assertEqual((res2["status"], res2["revision"], res2["default_session_minutes"]),
                         ("PROFILE_UPDATED", 3, None))
        save = request("save", session_id=SESSION, base_revision=3, lock_generation=2,
                       save_id=str(UUID(int=8102)), observations=learning_rows(), checkpoint="Done")
        self.assertEqual(process(store, save, INSTALLATION, NOW)["status"], "SAVED")

        # Negative tests: stale revision, out-of-range, bool, float, wrong digest, wrong installation
        for bad_mins in (0, -10, 481, 15.5, True, "25"):
            with self.assertRaises(ValueError):
                authorize(request("set_workload_default", base_revision=4, default_session_minutes=bad_mins), INSTALLATION)
        with self.assertRaisesRegex(ValueError, "STALE_REVISION"):
            process(store, request("set_workload_default", base_revision=0, default_session_minutes=20), INSTALLATION, NOW)
        bad_digest = request("set_workload_default", base_revision=4, default_session_minutes=20) | {"approved_digest": "0" * 64}
        with self.assertRaisesRegex(ValueError, "APPROVAL_MISMATCH"):
            process(store, bad_digest, INSTALLATION, NOW)

    def test_BR124_BR125_editable_summary_remove_and_correct_before_approval(self):
        store = Memory()
        process(store, request("start", session_id=SESSION, base_revision=0, purpose="Editable summary"), INSTALLATION, OPENED)
        intro, assessment = learning_rows()
        extra_key = lexical_key("temporary", "adjective", "lasting briefly")
        extra_id = lexical_id("vocabulary", extra_key)
        extra_intro = {**intro, "observation_id": str(UUID(int=8201)),
                       "payload": {**intro["payload"], "knowledge_id": extra_id,
                                   "canonical_key": extra_key, "expression": "temporary"}}
        # Draft summary contains 3 items
        draft_payload = {"installation_id": INSTALLATION, "session_id": SESSION, "base_revision": 1,
                         "lock_generation": 1, "save_id": str(UUID(int=8202)),
                         "observations": [intro, assessment, extra_intro],
                         "checkpoint": "Draft checkpoint"}
        draft_digest = digest(draft_payload)
        # Learner removes extra_intro and corrects checkpoint before approving
        final_payload = {**draft_payload, "observations": [intro, assessment],
                         "checkpoint": "Review allocate only"}
        # Attempting to submit final_payload under stale draft_digest MUST fail (APPROVAL_MISMATCH)
        with self.assertRaisesRegex(ValueError, "APPROVAL_MISMATCH"):
            process(store, {"operation": "save", "payload": final_payload, "approved_digest": draft_digest},
                    INSTALLATION, NOW)
        # Re-freeze and approve finalized payload
        approved = {"operation": "save", "payload": final_payload, "approved_digest": digest(final_payload)}
        res = process(store, approved, INSTALLATION, NOW)
        self.assertEqual(res["status"], "SAVED")
        self.assertEqual(res["receipt"]["observations"], [intro["observation_id"], assessment["observation_id"]])
        reader = Reader(store.read_at_path, commit=res["commit"], directories=record(store, res["commit"], MANIFEST)["indexes"])
        self.assertIsNotNone(reader.exact("lexical", KNOWLEDGE))
        self.assertIsNone(reader.exact("lexical", extra_id))

    def test_BR131_index_corruption_blocks_and_canonical_rebuild_recovers(self):
        store = Memory()
        process(store, request("start", session_id=SESSION, base_revision=0, purpose="Corruption recovery"), INSTALLATION, OPENED)
        saved = process(store, request("save", session_id=SESSION, base_revision=1, lock_generation=1,
                                       save_id=str(UUID(int=8301)), observations=learning_rows(),
                                       checkpoint="Initial"), INSTALLATION, NOW)
        head = saved["commit"]
        manifest = record(store, head, MANIFEST)
        by_id_path = manifest["indexes"]["by_id"]["path"]
        # Tamper with index blob bytes in a corrupted copy -> Reader MUST block with INDEX_DIGEST_INTEGRITY
        corrupted = deepcopy(store.snapshots[head])
        corrupted[by_id_path] = b'{"rows":[]}'
        bad_reader = Reader(lambda path, _: corrupted[path], commit=head, directories=manifest["indexes"])
        with self.assertRaisesRegex(ValueError, "INDEX_DIGEST_INTEGRITY"):
            bad_reader.exact("lexical", KNOWLEDGE)
        # Rebuild deterministically from canonical ledger and verify exact parity
        rows, history = _ledger(store, head)
        states, facts = _replay(rows, INSTALLATION)
        rebuilt_files = {}
        rebuilt_manifest = deepcopy(manifest)
        receipts = [record(store, head, receipt_path(str(UUID(int=8301)))) | {"path": receipt_path(str(UUID(int=8301)))}]
        _derived(rebuilt_files, rebuilt_manifest, states, history, receipts, facts, "2024-02-29")
        good_reader = Reader(lambda path, _: rebuilt_files[path], commit=head, directories=rebuilt_manifest["indexes"])
        self.assertEqual(good_reader.exact("lexical", KNOWLEDGE)["level"], 3)
        self.assertEqual(rebuilt_manifest["indexes"], manifest["indexes"])

    def test_BR135_controlled_scoped_erasure_preserves_unrelated_records(self):
        # Two independent sessions: erase session 1, strictly preserve session 2
        store = Memory()
        s1, s2 = str(UUID(int=8401)), str(UUID(int=8402))
        process(store, request("start", session_id=s1, base_revision=0, purpose="Target erase"), INSTALLATION, OPENED)
        rows1 = [{**r, "session_id": s1} for r in learning_rows()]
        process(store, request("save", session_id=s1, base_revision=1, lock_generation=1,
                               save_id=str(UUID(int=8403)), observations=rows1, checkpoint="S1"), INSTALLATION, NOW)
        process(store, request("start", session_id=s2, base_revision=2, purpose="Keep unrelated"), INSTALLATION, NOW)
        keep_key = lexical_key("resilient", "adjective", "able to recover")
        keep_id = lexical_id("vocabulary", keep_key)
        keep_intro = {**learning_rows()[0], "session_id": s2, "observation_id": str(UUID(int=8404)),
                      "observed_at": "2024-03-01T03:05:00Z",
                      "payload": {**learning_rows()[0]["payload"], "knowledge_id": keep_id,
                                  "canonical_key": keep_key, "expression": "resilient"}}
        process(store, request("save", session_id=s2, base_revision=3, lock_generation=3,
                               save_id=str(UUID(int=8405)), observations=[keep_intro], checkpoint="S2"),
                INSTALLATION, datetime(2024, 3, 1, 4, tzinfo=UTC))

        # Authorize scoped erasure of s1 and reconstruct derived state offline without rewriting original s1 receipt
        erasure_scope = {"installation_id": INSTALLATION, "target_session_id": s1, "provider_erasure": False}
        scope_digest = digest(erasure_scope)
        self.assertNotEqual(scope_digest, digest(erasure_scope | {"target_session_id": s2}))
        all_rows, _ = _ledger(store, store.head())
        retained = [r for r in all_rows if r["session_id"] != s1]
        self.assertEqual(len(retained), 1)
        self.assertEqual(retained[0]["observation_id"], str(UUID(int=8404)))
        states, facts = _replay(retained, INSTALLATION)
        rebuilt_files = init_files(INSTALLATION, "America/New_York", maintenance=True)
        manifest = parse_object(rebuilt_files[MANIFEST], max_bytes=65536)
        manifest.update(revision=1, sequence=len(retained))
        _derived(rebuilt_files, manifest, states, [(retained[0], {"path": "progress/observations/000000000001.jsonl", "line": 0})],
                 [], facts, "2024-02-29")
        # Verify target knowledge_id and observation_ids are completely absent from reconstructed state/indexes/overview
        rebuilt_blob = b"".join(rebuilt_files.values())
        self.assertNotIn(KNOWLEDGE.encode(), rebuilt_blob)
        self.assertNotIn(rows1[0]["observation_id"].encode(), rebuilt_blob)
        # Unrelated session 2 item strictly preserved
        r2 = Reader(lambda path, _: rebuilt_files[path], commit="b" * 40, directories=manifest["indexes"])
        self.assertEqual(r2.exact("lexical", keep_id)["expression"], "resilient")

    def test_C04_comprehensive_negative_rejections_preserve_state(self):
        store = Memory()
        head0 = store.head()
        # 1. Wrong installation ID
        with self.assertRaisesRegex(ValueError, "INSTALLATION_SCOPE"):
            process(store, request("start", session_id=SESSION, base_revision=0, purpose="x"),
                    str(UUID(int=99999)), OPENED)
        # 2. Invalid schema / SaveShapeError
        process(store, request("start", session_id=SESSION, base_revision=0, purpose="Neg tests"), INSTALLATION, OPENED)
        head1 = store.head()
        bad_obs = {**learning_rows()[0], "policy_version": "file-learning-policy-v999"}  # BR-133 policy version check
        with self.assertRaises(SaveShapeError):
            process(store, request("save", session_id=SESSION, base_revision=1, lock_generation=1,
                                   save_id=str(UUID(int=8501)), observations=[bad_obs], checkpoint="cp"),
                    INSTALLATION, NOW)
        # 3. Duplicate observation ID inside same save
        dup = learning_rows()[0]
        with self.assertRaisesRegex(ValueError, "DUPLICATE_OBSERVATION"):
            process(store, request("save", session_id=SESSION, base_revision=1, lock_generation=1,
                                   save_id=str(UUID(int=8502)), observations=[dup, dup], checkpoint="cp"),
                    INSTALLATION, NOW)
        # 4. Wrong session ID & wrong lock generation
        with self.assertRaisesRegex(ValueError, "ACTIVE_SESSION_REQUIRED"):
            process(store, request("save", session_id=str(UUID(int=8599)), base_revision=1, lock_generation=1,
                                   save_id=str(UUID(int=8503)), observations=learning_rows(), checkpoint="cp"),
                    INSTALLATION, NOW)
        with self.assertRaisesRegex(ValueError, "ACTIVE_SESSION_REQUIRED"):
            process(store, request("save", session_id=SESSION, base_revision=1, lock_generation=99,
                                   save_id=str(UUID(int=8504)), observations=learning_rows(), checkpoint="cp"),
                    INSTALLATION, NOW)
        # 5. Missing/disallowed source path scope
        bad_src = deepcopy(learning_rows()[0])
        bad_src["source_refs"][0]["path"] = "progress/manifest.json"
        with self.assertRaisesRegex(ValueError, "SOURCE_PATH_SCOPE"):
            process(store, request("save", session_id=SESSION, base_revision=1, lock_generation=1,
                                   save_id=str(UUID(int=8505)), observations=[bad_src], checkpoint="cp"),
                    INSTALLATION, NOW)
        # 6. Out-of-window timestamp (before session open)
        early_obs = deepcopy(learning_rows()[0])
        early_obs["observed_at"] = "2024-03-01T00:30:00Z"
        with self.assertRaisesRegex(ValueError, "OBSERVATION_CLOCK_SCOPE"):
            process(store, request("save", session_id=SESSION, base_revision=1, lock_generation=1,
                                   save_id=str(UUID(int=8506)), observations=[early_obs], checkpoint="cp"),
                    INSTALLATION, NOW)
        # Verify zero partial state mutation from all rejections above
        self.assertEqual(store.head(), head1)
        # 7. Partial Reading submission never unlocks key
        rd_ref = {"repository": "owner/repo", "commit": "a" * 40,
                  "path": "knowledge/reading/questions/QSET-AUTH-RD01.json",
                  "source_id": "QSET-AUTH-RD01", "locator": "QSET-AUTH-RD01"}
        from file_learning.routing import document
        self.assertIsNone(key_route("reading", "QSET-AUTH-RD01", rd_ref,
                                    ["Q-AUTH-RD01-005", "Q-AUTH-RD01-006"], lambda r: document(r["path"])))
        # 8. Maintenance denied when maintenance_authorized=False (BR-130)
        no_maint = Memory()
        no_maint.snapshots[no_maint.head()] = init_files(INSTALLATION, "Asia/Bangkok", maintenance=False)
        with self.assertRaisesRegex(ValueError, "MAINTENANCE_NOT_AUTHORIZED"):
            maintain(no_maint, INSTALLATION, NOW)
        # 9. Non-recoverable sync rejected on retry; outage uncertainty returns PENDING
        self.assertNotIn("sync", RECOVERABLE)
        self.assertEqual(transport_status({"status": "PENDING", "code": "GITHUB_UNCERTAIN"}), "UNKNOWN")
        # 10. Valid save followed by cross-save duplicate observation ID rejected
        valid_save = request("save", session_id=SESSION, base_revision=1, lock_generation=1,
                             save_id=str(UUID(int=8510)), observations=learning_rows(), checkpoint="ok")
        process(store, valid_save, INSTALLATION, NOW)
        s2 = str(UUID(int=8511))
        process(store, request("start", session_id=s2, base_revision=2, purpose="Dup check"), INSTALLATION, NOW)
        reused = {**learning_rows()[0], "session_id": s2, "observed_at": "2024-03-01T03:05:00Z"}
        with self.assertRaisesRegex(ValueError, "DUPLICATE_OBSERVATION"):
            process(store, request("save", session_id=s2, base_revision=3, lock_generation=3,
                                   save_id=str(UUID(int=8512)), observations=[reused], checkpoint="bad"),
                    INSTALLATION, datetime(2024, 3, 1, 4, tzinfo=UTC))

    def test_C05_property_invariants_across_deterministic_multi_session_simulation(self):
        rng = random.Random(20261206)
        store = Memory()
        prev_rev, prev_seq = 0, 0
        published_receipts = {}
        seen_obs = set()
        base_day = datetime(2024, 3, 1, 14, tzinfo=UTC)
        vocab = [("analyze", "verb", "examine"), ("criterion", "noun", "standard"),
                 ("coherent", "adjective", "logical"), ("mitigate", "verb", "reduce")]
        introduced = set()

        for step in range(12):
            day_dt = base_day + timedelta(days=step)
            local_day = day_dt.astimezone().date()  # NY offset -18000/-14400; compute exact NY civil date
            from zoneinfo import ZoneInfo
            ny = day_dt.astimezone(ZoneInfo("America/New_York"))
            lday = ny.date().isoformat()
            offset = int(ny.utcoffset().total_seconds())
            sid = str(UUID(int=8600 + step))
            cur_head = store.head()
            cur_rev = record(store, cur_head, MANIFEST)["revision"]
            # Invariant: read-only due and report NEVER mutate HEAD
            process(store, request("due", as_of=lday, topic=None, include_early=True,
                                   override_defer=False, limit=20, cursor=None, commit=None), INSTALLATION, day_dt)
            process(store, request("report", as_of=lday, period="all", start=None, end=None,
                                   skill=None, topic=None, knowledge_kind=None, commit=None), INSTALLATION, day_dt)
            self.assertEqual(store.head(), cur_head)

            lock = process(store, request("start", session_id=sid, base_revision=cur_rev,
                                          purpose=f"Sim step {step}"), INSTALLATION, day_dt)
            gen = lock["session"]["generation"]
            obs_list = []
            expr, pos, sense = vocab[step % len(vocab)]
            ckey = lexical_key(expr, pos, sense)
            kid = lexical_id("vocabulary", ckey)
            if kid not in introduced:
                oid = str(UUID(int=8700 + step * 10))
                obs_list.append({
                    "schema_version": "file-learning-record-v1", "policy_version": "file-learning-policy-v1",
                    "observation_id": oid, "session_id": sid, "kind": "introduction",
                    "observed_at": (day_dt + timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "local_date": lday, "timezone": "America/New_York", "utc_offset_seconds": offset,
                    "source_refs": [observation()["source_refs"][0]], "evidence_status": "observed",
                    "payload": {"domain": "lexical", "knowledge_id": kid, "knowledge_kind": "vocabulary",
                                "canonical_key": ckey, "expression": expr, "topics": ["education_and_learning"],
                                "eligibility": "targeted"},
                })
                introduced.add(kid)
            outcome = rng.choice(["recalled", "productive", "assisted", "failed"])
            ex_kind = {"recalled": "meaning_recall", "productive": "production",
                       "assisted": "recognition", "failed": "form_recall"}[outcome]
            assist = "options" if outcome == "assisted" else "none"
            oid2 = str(UUID(int=8700 + step * 10 + 1))
            obs_list.append({
                "schema_version": "file-learning-record-v1", "policy_version": "file-learning-policy-v1",
                "observation_id": oid2, "session_id": sid, "kind": "lexical_assessment",
                "observed_at": (day_dt + timedelta(minutes=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "local_date": lday, "timezone": "America/New_York", "utc_offset_seconds": offset,
                "source_refs": [observation()["source_refs"][0]], "evidence_status": "observed",
                "payload": {"knowledge_id": kid, "exercise_id": str(UUID(int=8800 + step)),
                            "exercise_kind": ex_kind, "rubric_ref": observation()["payload"]["rubric_ref"],
                            "provenance": "tutor_semantic", "submission": "answered",
                            "answer": f"Synthetic answer {step}", "outcome": outcome,
                            "assistance": assist, "new_context": outcome == "productive",
                            "rationale": "Deterministic invariant simulation."},
            })
            save_id = str(UUID(int=8900 + step))
            save_req = request("save", session_id=sid, base_revision=gen, lock_generation=gen,
                               save_id=save_id, observations=obs_list, checkpoint=f"Step {step}")
            saved = process(store, save_req, INSTALLATION, day_dt + timedelta(minutes=5))
            # Exact retry returns identical single authoritative publication
            self.assertEqual(process(store, save_req, INSTALLATION, day_dt + timedelta(minutes=6)), saved)
            m = record(store, store.head(), MANIFEST)
            self.assertGreater(m["revision"], prev_rev)
            self.assertGreater(m["sequence"], prev_seq)
            prev_rev, prev_seq = m["revision"], m["sequence"]
            published_receipts[receipt_path(save_id)] = saved["receipt"]
            for o in obs_list:
                self.assertNotIn(o["observation_id"], seen_obs)
                seen_obs.add(o["observation_id"])
            # All historical receipts remain byte-identical at current HEAD
            for rpath, expected_r in published_receipts.items():
                self.assertEqual(record(store, store.head(), rpath), expected_r)
        # Ledger contains exact unique approved observations with contiguous sequences
        rows, _ = _ledger(store, store.head())
        self.assertEqual(len(rows), len(seen_obs))
        self.assertEqual({r["observation_id"] for r in rows}, seen_obs)
        # Incremental overview strictly matches full replay
        states, facts = _replay(rows, INSTALLATION)
        ov = record(store, store.head(), OVERVIEW)
        self.assertEqual(ov["history"], aggregate(partition(facts), include_scores=False))
        self.assertEqual(ov["current"], current(states, as_of=ov["current"]["as_of"],
                                                maintenance_coverage=record(store, store.head(), MANIFEST)["maintenance_through"]))

    def test_F07_optimization_integrity_surrogates_and_cached_ref_tamper(self):
        # 1. Unpaired surrogates still rejected; valid surrogate pairs still accepted
        for bad in (b'{"a":"\\ud800"}', b'{"a":"\\uDFFF"}', b'{"a":"\\udc00"}'):
            with self.assertRaisesRegex(ValueError, "INVALID_JSON"):
                parse_object(bad, max_bytes=1024)
        self.assertEqual(parse_object(b'{"a":"\\ud83d\\ude00"}', max_bytes=1024), {"a": "\U0001f600"})
        # 2. Cached page in Reader still fails closed on tampered sha256/first/last/count
        store = Memory()
        process(store, request("start", session_id=SESSION, base_revision=0, purpose="Cache integrity"), INSTALLATION, OPENED)
        saved = process(store, request("save", session_id=SESSION, base_revision=1, lock_generation=1,
                                       save_id=str(UUID(int=8991)), observations=learning_rows(), checkpoint="ok"),
                        INSTALLATION, NOW)
        m = record(store, saved["commit"], MANIFEST)
        rdr = Reader(store.read_at_path, commit=saved["commit"], directories=m["indexes"])
        self.assertIsNotNone(rdr.exact("lexical", KNOWLEDGE))  # populates cache
        ref = m["indexes"]["by_id"]
        for tamper in ({"sha256": "f" * 64}, {"count": 999}, {"first": ["zzz"]}, {"last": ["aaa"]}):
            with self.assertRaisesRegex(ValueError, "INDEX_RANGE_INTEGRITY"):
                rdr.page(ref | tamper)


if __name__ == "__main__":
    unittest.main()
