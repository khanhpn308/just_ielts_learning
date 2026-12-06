"""F11 date rollover and adaptive review acceptance, isolated in-memory stores."""
import os
import unittest
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from file_learning.analytics import aggregate, current, partition
from file_learning.indexes import Reader
from file_learning.srs import assess_error, assess_grammar, assess_lexical, record_error
from file_learning.storage import ACTIVE, CHECKPOINT, MANIFEST, OVERVIEW, _ledger, _replay, maintain, process, record
from file_learning.test_records import observation
from file_learning.test_srs import event, prior
from file_learning.test_storage import INSTALLATION, KNOWLEDGE, NOW, OPENED, Memory, learning_rows, request


def reader(store):
    head = store.head()
    return Reader(store.read_at_path, commit=head, directories=record(store, head, MANIFEST)["indexes"])


def report_request(installation, day):
    from file_learning.records import digest
    payload = dict(installation_id=installation, as_of=day, period="all", start=None,
                   end=None, skill=None, topic=None, knowledge_kind=None, commit=None)
    return dict(operation="report", payload=payload, approved_digest=digest(payload))


class AdaptiveTests(unittest.TestCase):
    def setUp(self):
        self.store = Memory()
        self.sid = observation()["session_id"]
        process(self.store, request("start", session_id=self.sid, base_revision=0,
                                    purpose="Initial learning"), INSTALLATION, OPENED)
        process(self.store, request("save", session_id=self.sid, base_revision=1,
                                    lock_generation=1, save_id=str(UUID(int=1800)),
                                    observations=learning_rows(), checkpoint="Review allocate"),
                INSTALLATION, NOW)

    def assert_projection(self, day):
        head = self.store.head()
        rows, _ = _ledger(self.store, head)
        states, facts = _replay(rows, INSTALLATION)
        manifest = record(self.store, head, MANIFEST)
        overview = record(self.store, head, OVERVIEW)
        self.assertEqual(overview["current"], current(states, as_of=day,
                         maintenance_coverage=manifest["maintenance_through"]))
        self.assertEqual(overview["history"], aggregate(partition(facts), include_scores=False))

    def test_midnight_without_write_and_incremental_save_untouched_item(self):
        # Original session is on Feb 29 in New York, despite UTC March 1.
        head = self.store.head()
        self.assert_projection("2024-02-29")
        self.assertEqual(reader(self.store).ranked("2024-02-29")["total"], 0)
        self.assertEqual(reader(self.store).ranked("2024-03-01")["total"], 1)
        self.assertEqual(reader(self.store).ranked("2024-03-02")["total"], 1)
        result = process(self.store, report_request(INSTALLATION, "2024-03-02"),
                         INSTALLATION, datetime(2024, 3, 2, 12, tzinfo=UTC))
        self.assertEqual(result["current"]["domains"]["lexical"]["overdue"], 1)
        self.assertEqual(self.store.head(), head)
        sid = str(UUID(int=1801))
        opened = datetime(2024, 3, 2, 12, tzinfo=UTC)
        lock = process(self.store, request("start", session_id=sid, base_revision=2,
                       purpose="New unrelated vocabulary"), INSTALLATION, opened)
        other = learning_rows()[0]
        from file_learning.identity import lexical_id, lexical_key
        key = lexical_key("retain", "verb", "keep")
        other = {**other, "session_id": sid, "observation_id": str(UUID(int=1802)),
                 "observed_at": "2024-03-02T12:10:00Z", "local_date": "2024-03-02",
                 "payload": {**other["payload"], "knowledge_id": lexical_id("vocabulary", key),
                             "canonical_key": key, "expression": "retain"}}
        self.store.read_log.clear()
        save = request("save", session_id=sid, base_revision=3, lock_generation=3,
                       save_id=str(UUID(int=1803)), observations=[other], checkpoint="Review both")
        result = process(self.store, save, INSTALLATION, datetime(2024, 3, 2, 13, tzinfo=UTC))
        self.assertEqual(result["status"], "SAVED")
        self.assertEqual({p for p in self.store.read_log if p.startswith("progress/observations/")},
                         {"progress/observations/000000000003.jsonl"})
        self.assert_projection("2024-03-02")
        self.assertEqual(record(self.store, self.store.head(), OVERVIEW)["current"]["domains"]["lexical"]["overdue"], 1)
        self.assertEqual(process(self.store, save, INSTALLATION, datetime(2024, 3, 2, 13, tzinfo=UTC)), result)
        self.assertEqual(record(self.store, self.store.head(), ACTIVE), {"session": None})
        self.assertEqual(record(self.store, self.store.head(), CHECKPOINT)["checkpoint"]["next_action"], "Review both")

    def test_same_day_zero_overdue_matches_full_projection(self):
        from file_learning.storage import _overview_deltas
        from file_learning.srs import blank
        kid = ("lexical", "fixture")
        before = {**blank("lexical", "fixture"), "due": "2026-12-03"}
        after = {**before, "level": 3}
        overview = {"revision": 6, "current": current({kid: before}, as_of="2026-12-03")}
        manifest = {"revision": 7, "maintenance_through": None, "coverage": "complete"}
        _overview_deltas(overview, manifest, {kid: (before, after)}, indexes=None,
                         as_of="2026-12-03")
        self.assertEqual(overview["current"], current({kid: after}, as_of="2026-12-03"))
        self.assertEqual(overview["current"]["domains"]["lexical"]["overdue"], 0)

    def test_maintenance_rollover_matches_full_replay(self):
        later = datetime(2024, 3, 5, 12, tzinfo=UTC)
        self.store.read_log.clear()
        result = maintain(self.store, INSTALLATION, later)
        self.assertEqual(result["status"], "MAINTAINED")
        self.assertFalse(any(p.startswith("progress/observations/") for p in self.store.read_log))
        self.assert_projection("2024-03-05")
        self.assertEqual(maintain(self.store, INSTALLATION, later)["status"], "NO_CHANGES")

    def test_lexical_mastery_and_same_day_failure(self):
        item = prior("lexical", level=0, stage=0, due="2026-12-03")
        assisted = assess_lexical(item, event("assisted", "2026-12-03"))
        self.assertEqual((assisted["level"], assisted["stage"]), (1, 0))
        correct = assess_lexical(assisted, event("productive", "2026-12-04", identifier="p"))
        self.assertEqual((correct["level"], correct["stage"], correct["due"]), (3, 1, "2026-12-06"))
        failed = assess_lexical(correct, event("failed", "2026-12-06", identifier="f"))
        repeated = assess_lexical(failed, event("productive", "2026-12-06", identifier="r"))
        self.assertEqual((failed["level"], failed["stage"], failed["due"]), (0, 0, "2026-12-07"))
        self.assertEqual((repeated["stage"], repeated["due"], repeated["lapse_count"]), (0, "2026-12-07", 1))

    def test_grammar_and_error_lifecycle(self):
        g = prior("grammar", level=0, stage=0)
        guided = assess_grammar(g, event("guided_application", "2026-12-03"))
        self.assertEqual((guided["level"], guided["stage"]), (2, 0))
        independent = assess_grammar(guided, event("independent_use", "2026-12-04"))
        self.assertEqual((independent["level"], independent["stage"]), (3, 1))
        args = dict(group_id="k", skill="writing", classification="agreement", target="verb", knowledge_ids=[])
        error = record_error(None, event(day="2026-12-03", **args))
        corrected = assess_error(error, event("guided_repair", "2026-12-03"))
        self.assertEqual(corrected["status"], "corrected")
        practice = assess_error(corrected, event("independent_correct", "2026-12-04"))
        same = assess_error(practice, event("independent_correct", "2026-12-04", identifier="same"))
        self.assertEqual(same["status"], "practising")
        resolved = assess_error(same, event("independent_correct", "2026-12-05", identifier="second"))
        self.assertEqual(resolved["status"], "resolved")
        reopened = record_error(resolved, event(day="2026-12-06", identifier="repeat", **args))
        self.assertEqual((reopened["knowledge_id"], reopened["status"], reopened["occurrence_count"],
                          reopened["recurrence_count"], reopened["due"]), ("k", "reopened", 2, 1, "2026-12-07"))


@unittest.skipUnless(os.environ.get("F11_BASELINE_DIR"), "hosted F10 fixture required")
class F10SnapshotTests(unittest.TestCase):
    def test_frozen_f10_due_and_read_only_rollover(self):
        root = Path(os.environ["F11_BASELINE_DIR"])
        store = Memory()
        head = "947c9a56c639c5da48e16307fb453afd9c23132e"
        store.active_head = head
        store.snapshots = {head: {str(p.relative_to(root)): p.read_bytes()
                                  for p in (root / "progress").rglob("*") if p.is_file()}}
        manifest = record(store, head, MANIFEST)
        self.assertEqual((manifest["revision"], manifest["sequence"]), (6, 40))
        self.assertEqual(record(store, head, ACTIVE), {"session": None})
        self.assertEqual(record(store, head, CHECKPOINT)["checkpoint"]["save_id"],
                         "e5c2cf29-8e24-4ffc-a4a1-cb30d8658c34")
        before = reader(store).ranked("2026-12-03", limit=100)
        after = reader(store).ranked("2026-12-04", limit=100)
        self.assertEqual((before["total"], after["total"]), (6, 22))
        self.assertEqual(before["items"][0]["domain"], "error")
        for day, expected in [("2026-12-03", (6, 0)), ("2026-12-04", (22, 6))]:
            result = process(store, report_request(manifest["installation_id"], day),
                             manifest["installation_id"], datetime(2026, 12, 3, tzinfo=UTC))
            domains = result["current"]["domains"].values()
            self.assertEqual((sum(x.get("due", 0) for x in domains),
                              sum(x.get("overdue", 0) for x in domains)), expected)
        self.assertEqual(store.head(), head)
        self.assertEqual(len(store.snapshots), 1)
        print("F11_F10_BASELINE_READ_ONLY_PASS revision=6 sequence=40 due=6 next_due=22 overdue=6")
        # Exercise two actual follow-up saves using the F10 baseline in Memory.
        # No GitHub request is issued and no authoritative ref can be modified.
        from file_learning.records import digest
        installation = manifest["installation_id"]
        kid = "373ffe1e-eb4d-5fdc-acdf-581d1a401267"  # rote learning
        def req(op, **payload):
            payload["installation_id"] = installation
            return {"operation": op, "payload": payload, "approved_digest": digest(payload)}
        for index, (day, utc_day, base_revision, outcome, expected) in enumerate([
            ("2026-12-03", "2026-12-03", 6, "productive", (3, 0, "2026-12-04")),
            ("2026-12-04", "2026-12-04", 8, "failed", (0, 0, "2026-12-05")),
        ]):
            sid, save_id, oid = [str(UUID(int=1900 + index * 4 + j)) for j in range(3)]
            opened = datetime.fromisoformat(utc_day + "T01:00:00+00:00")
            now = datetime.fromisoformat(utc_day + "T02:00:00+00:00")
            lock = process(store, req("start", session_id=sid, base_revision=base_revision,
                                      purpose="F11 synthetic review"), installation, opened)
            self.assertEqual(lock["status"], "LOCKED")
            row = observation(knowledge_id=kid, outcome=outcome,
                              answer=("Rote learning alone may not promote critical thinking."
                                      if outcome == "productive" else "Learning by rote means random guessing."),
                              rationale="Synthetic F11 evidence fixture, not real learner assessment.")
            row.update(session_id=sid, observation_id=oid, timezone="Asia/Bangkok",
                       utc_offset_seconds=25200, observed_at=utc_day + "T01:30:00Z", local_date=day)
            save = req("save", session_id=sid, base_revision=base_revision+1,
                       lock_generation=base_revision+1, save_id=save_id,
                       observations=[row], checkpoint="F11 isolated next review")
            result = process(store, save, installation, now)
            self.assertEqual(result["status"], "SAVED")
            self.assertEqual(result["receipt"]["sequence"], 41+index)
            self.assertEqual(result["receipt"]["revision"], base_revision+2)
            self.assertEqual(process(store, save, installation, now), result)
            self.assertEqual(record(store, store.head(), ACTIVE), {"session": None})
            state = reader(store).exact("lexical", kid)
            self.assertEqual((state["level"], state["stage"], state["due"]), expected)
            rows, _ = _ledger(store, store.head())
            states, facts = _replay(rows, installation)
            overview = record(store, store.head(), OVERVIEW)
            self.assertEqual(overview["current"], current(states, as_of=day))
            self.assertEqual(overview["history"], aggregate(partition(facts), include_scores=False))
            self.assertEqual(record(store, store.head(), CHECKPOINT)["checkpoint"]["save_id"], save_id)
        self.assertEqual(record(store, head, MANIFEST)["revision"], 6)
        self.assertEqual(record(store, head, MANIFEST)["sequence"], 40)
        print("F11_F10_ADAPTIVE_SAVE_RECOVERY_PASS isolated_revision=10 isolated_sequence=42 baseline=6/40")

