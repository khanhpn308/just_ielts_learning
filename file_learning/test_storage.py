import json
import unittest
from datetime import UTC, datetime
from hashlib import sha1
from uuid import UUID

from file_learning.analytics import aggregate, current, partition
from file_learning.github_worker import issue_request, provider_stale
from file_learning.identity import lexical_id, lexical_key
from file_learning.indexes import Reader
from file_learning.records import canonical, digest
from file_learning.storage import (
    ACTIVE,
    MANIFEST,
    OVERVIEW,
    _ledger,
    _replay,
    init_files,
    maintain,
    process,
    record,
)
from file_learning.sync import plan_changes
from file_learning.test_records import observation
from file_learning.test_srs import VECTORS

INSTALLATION = "00000000-0000-4000-8000-000000000011"
SESSION = observation()["session_id"]
SAVE = "00000000-0000-4000-8000-000000000102"
OPENED = datetime(2024, 3, 1, 1, tzinfo=UTC)
NOW = datetime(2024, 3, 1, 3, tzinfo=UTC)
KEY = lexical_key("allocate", "verb", "assign")
KNOWLEDGE = lexical_id("vocabulary", KEY)


class Memory:
    def __init__(self):
        self.snapshots = {}
        self.active_head = "0" * 40
        self.snapshots[self.active_head] = init_files(INSTALLATION, "America/New_York", maintenance=True)
        self.receipts = {}
        self.parents = {}
        self.receipt_edits = set()
        self.before_publish = None
        self.read_log = []

    def head(self):
        return self.active_head

    def paths(self, head, prefix):
        return sorted(path for path in self.snapshots[head] if path.startswith(prefix))

    def read(self, head, path, *, optional=False):
        self.read_log.append(path)
        return self.snapshots[head].get(path) if optional else self.snapshots[head][path]

    def read_at_path(self, path, head):
        return self.read(head, path)

    def publish(self, head, changes, title, *, rebuild=False, remove=()):
        if self.before_publish is not None:
            callback, self.before_publish = self.before_publish, None
            callback()
        if head != self.head():
            raise ValueError("STALE_HEAD")
        new_head = sha1(canonical([head, sorted(changes)])).hexdigest()
        self.parents[new_head] = head
        self.snapshots[new_head] = {path: raw for path, raw in self.snapshots[head].items()
                                    if path not in remove} | changes
        for path in changes:
            if path.startswith("progress/receipts/"):
                if path in self.receipts:
                    self.receipt_edits.add(path)
                self.receipts[path] = new_head
        self.active_head = new_head
        return new_head

    def receipt_commit(self, head, path):
        if path in self.receipt_edits:
            raise ValueError("PUBLICATION_UNCERTAIN")
        return self.receipts[path]

    def publication_parent(self, commit):
        return self.parents[commit]

    def verify_source(self, source):
        if not source["path"].startswith(("knowledge/", "rules/")):
            raise ValueError("SOURCE_PATH_SCOPE")


def request(operation, **payload):
    payload["installation_id"] = INSTALLATION
    return {"operation": operation, "payload": payload, "approved_digest": digest(payload)}


def learning_rows():
    assessment = observation(knowledge_id=KNOWLEDGE)
    intro = {**assessment, "kind": "introduction", "observation_id": str(UUID(int=10)),
             "payload": {"knowledge_id": KNOWLEDGE, "domain": "lexical", "knowledge_kind": "vocabulary",
                         "canonical_key": KEY, "expression": "allocate", "topics": ["study"],
                         "eligibility": "targeted"}}
    return [intro, assessment]


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.store = Memory()
        self.start = request("start", session_id=SESSION, base_revision=0, purpose="Vocabulary practice")
        self.save = request("save", session_id=SESSION, base_revision=1, lock_generation=1, save_id=SAVE,
                            observations=learning_rows(), checkpoint="Review allocate tomorrow")

    def test_frozen_persistence_vectors(self):
        cases = json.loads(VECTORS.read_bytes())["cases"]
        executed = set()
        for case in cases:
            key = case["id"]
            if not key.startswith("S"):
                continue
            with self.subTest(vector=key):
                before = self.store.head()
                if key == "S01":
                    lock = process(self.store, self.start, INSTALLATION, OPENED)
                    second = request("start", session_id=str(UUID(int=502)), base_revision=1, purpose="Other task")
                    result = process(self.store, second, INSTALLATION, NOW)
                    self.assertEqual(self.store.head(), lock["commit"])
                    actual = {"allow_new": result["status"] == "LOCKED"}
                elif key == "S02":
                    with self.assertRaisesRegex(ValueError, "APPROVAL_MISMATCH"):
                        process(self.store, self.save | {"approved_digest": ""}, INSTALLATION, NOW)
                    actual = {"learning_commit": self.store.head() != before}
                elif key == "S03":
                    outcome = maintain(self.store, INSTALLATION, NOW)
                    self.assertEqual(outcome["status"], "NO_CHANGES")
                    actual = {"upstream_check": False, "upstream_sync": False}
                    self.assertFalse(hasattr(self.store, "sync"))
                    self.assertEqual(self.store.head(), before)
                elif key == "S04":
                    paths = {path: {"mode": "100644"} for path in case["input"]["upstream_paths"]}
                    changes, _ = plan_changes({}, paths)
                    rejected = "progress/state/x.jsonl" not in changes
                    actual = {"reject_protected_path": rejected, "preserve_progress": rejected}
                self.assertEqual(actual, case["expected"])
                executed.add(key)
        self.assertEqual(executed, {"S01", "S02", "S03", "S04"})

    def test_atomic_save_verified_retry_and_cross_chat_checkpoint(self):
        lock = process(self.store, self.start, INSTALLATION, OPENED)
        self.assertEqual(lock["status"], "LOCKED")
        result = process(self.store, self.save, INSTALLATION, NOW)
        self.assertEqual(result["status"], "SAVED")
        self.assertEqual(result["receipt"]["counts"], {"introduction": 1, "lexical_assessment": 1})
        self.assertEqual(record(self.store, result["commit"], ACTIVE), {"session": None})
        self.assertEqual(len(self.store.snapshots), 3)
        self.assertEqual(process(self.store, self.save, INSTALLATION, NOW), result)
        changed = request("save", **(self.save["payload"] | {"checkpoint": "changed"}))
        with self.assertRaisesRegex(ValueError, "RECEIPT_CONFLICT"):
            process(self.store, changed, INSTALLATION, NOW)
        self.assertEqual(self.store.head(), result["commit"])

    def test_conflict_idempotency_and_no_unapproved_publish(self):
        bad = self.save | {"approved_digest": "wrong"}
        with self.assertRaisesRegex(ValueError, "APPROVAL_MISMATCH"):
            process(self.store, bad, INSTALLATION, NOW)
        lock = process(self.store, self.start, INSTALLATION, OPENED)
        second = request("start", session_id=str(UUID(int=990)), base_revision=1, purpose="Other task")
        self.assertEqual(process(self.store, second, INSTALLATION, NOW)["status"], "RESUME_ACTIVE")
        self.assertEqual(self.store.head(), lock["commit"])

    def test_maintenance_catchup_and_no_op(self):
        process(self.store, self.start, INSTALLATION, OPENED)
        process(self.store, self.save, INSTALLATION, NOW)
        start = self.start.copy()
        start = request("start", **(start["payload"] | {"base_revision": 2, "session_id": str(UUID(int=993))}))
        lock = process(self.store, start, INSTALLATION, NOW)
        later = datetime(2024, 3, 5, 12, tzinfo=UTC)
        self.store.read_log.clear()
        result = maintain(self.store, INSTALLATION, later)
        self.assertFalse(any(path.startswith("progress/observations/") for path in self.store.read_log))
        self.assertEqual((result["status"], result["count"]), ("MAINTAINED", 3))
        self.assertEqual(record(self.store, result["commit"], ACTIVE)["session"], lock["session"])
        self.assertEqual(record(self.store, result["commit"], MANIFEST)["sequence"], 5)
        self.assertEqual(maintain(self.store, INSTALLATION, later)["status"], "NO_CHANGES")

    def test_incremental_save_and_maintenance_match_full_replay(self):
        process(self.store, self.start, INSTALLATION, OPENED)
        process(self.store, self.save, INSTALLATION, NOW)
        next_session = str(UUID(int=552))
        lock = request("start", session_id=next_session, base_revision=2, purpose="Independent recall")
        process(self.store, lock, INSTALLATION, NOW)
        after = datetime(2024, 3, 2, 13, tzinfo=UTC)
        second = observation(knowledge_id=KNOWLEDGE)
        second.update(session_id=next_session, observation_id=str(UUID(int=801)),
                      observed_at="2024-03-02T12:50:00Z", local_date="2024-03-02")
        saved = request("save", session_id=next_session, base_revision=3, lock_generation=3,
                        save_id=str(UUID(int=890)), observations=[second], checkpoint="Use in another context")
        self.store.read_log.clear()
        self.assertEqual(process(self.store, saved, INSTALLATION, after)["status"], "SAVED")
        self.assertEqual({p for p in self.store.read_log if p.startswith("progress/observations/")},
                         {"progress/observations/000000000003.jsonl"})
        maintain(self.store, INSTALLATION, datetime(2024, 3, 13, 13, tzinfo=UTC))
        head = self.store.head()
        rows, _ = _ledger(self.store, head)
        states, facts = _replay(rows, INSTALLATION)
        manifest = record(self.store, head, MANIFEST)
        overview = record(self.store, head, OVERVIEW)
        self.assertEqual(overview["history"], aggregate(partition(facts), include_scores=False))
        self.assertEqual(overview["current"], current(states, as_of=overview["current"]["as_of"],
                                                       maintenance_coverage=manifest["maintenance_through"]))
        reader = Reader(self.store.read_at_path, commit=head, directories=manifest["indexes"])
        actual = reader.exact("lexical", KNOWLEDGE)
        state = states["lexical", KNOWLEDGE]
        self.assertEqual(actual, {key: value for key, value in state.items() if key != "days"})

    def test_explicit_correction_keeps_original_evidence_in_ledger(self):
        process(self.store, self.start, INSTALLATION, OPENED)
        saved = process(self.store, self.save, INSTALLATION, NOW)
        next_session = str(UUID(int=200))
        lock = request("start", session_id=next_session, base_revision=2, purpose="Correct assessment")
        process(self.store, lock, INSTALLATION, NOW)
        original = learning_rows()[1]
        revised = original["payload"] | {"outcome": "failed", "rationale": "Learner corrected the assessment."}
        correction = {**original, "kind": "correction", "session_id": next_session,
                      "observed_at": "2024-03-01T03:10:00Z", "observation_id": str(UUID(int=201)),
                      "payload": {"target_id": original["observation_id"], "replacement": revised,
                                  "reason": "The expression was used in the wrong sense."}}
        amended = request("save", session_id=next_session, base_revision=3, lock_generation=3,
                          save_id=str(UUID(int=202)), observations=[correction], checkpoint="Retest meaning")
        process(self.store, amended, INSTALLATION, datetime(2024, 3, 1, 4, tzinfo=UTC))
        rows, _ = _ledger(self.store, self.store.head())
        self.assertEqual(rows[1]["payload"]["outcome"], "productive")
        self.assertEqual(rows[-1]["kind"], "correction")
        facts = record(self.store, self.store.head(), OVERVIEW)["history"]
        self.assertEqual((facts["assessment_lapses"], facts["learned_vocabulary_unique"]), (1, 0))
        self.assertEqual(record(self.store, saved["commit"], OVERVIEW)["history"]["assessment_lapses"], 0)

    def test_cas_and_stale_revision(self):
        self.store.before_publish = lambda: process(self.store, self.start, INSTALLATION, OPENED)
        with self.assertRaisesRegex(ValueError, "STALE_HEAD"):
            process(self.store, self.start, INSTALLATION, OPENED)
        stale = request("save", **(self.save["payload"] | {"base_revision": 0}))
        with self.assertRaisesRegex(ValueError, "STALE_REVISION"):
            process(self.store, stale, INSTALLATION, NOW)
        self.assertEqual(len(self.store.snapshots), 2)

    def test_owner_attribution_and_replay_scope(self):
        owner = {"login": "owner", "id": 71}
        issue = {"title": "IELTS learning request", "user": owner, "body": canonical(self.save).decode(),
                 "author_association": "OWNER"}
        event = {"issue": issue, "action": "opened", "sender": owner}
        self.assertEqual(issue_request(event, "owner", owner), self.save)
        for modified in (event | {"action": "edited"}, event | {"sender": owner | {"id": 89}}):
            with self.assertRaisesRegex(ValueError, "OWNER_ISSUE_REQUIRED"):
                issue_request(modified, "owner", owner)
        self.assertTrue(provider_stale(b'{"errors":[{"path":["createCommitOnBranch"],"type":"STALE_DATA"}]}'))

    def test_explicit_sync_allowlist(self):
        blob = {"mode": "100644", "sha": "test"}
        protected = ("progress/state/x.jsonl", "learner-config/source.json", ".github/workflows/evil.yml",
                     "file_learning/storage.py", "agent-runtime/core.md", "indexes/request_router.json")
        proposed = dict.fromkeys([*protected, "knowledge/new.md"], blob)
        self.assertEqual(plan_changes({}, proposed), ({"knowledge/new.md": blob}, len(protected)))
        with self.assertRaisesRegex(ValueError, "UPSTREAM_FILE_MODE_DENIED"):
            plan_changes({}, {"knowledge/symlink.md": blob | {"mode": "120000"}})
        with self.assertRaisesRegex(ValueError, "INVALID_SOURCE_PATH"):
            plan_changes({}, {"knowledge/../../escape.md": blob})
