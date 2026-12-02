"""Regression for Project issue #10; synthetic identities and local storage only."""
import unittest
from copy import deepcopy
from uuid import UUID

from file_learning.identity import lexical_id, lexical_key
from file_learning.records import OBSERVATION, SaveShapeError, validate_save_shape
from file_learning.routing import ROOT
from file_learning.storage import ACTIVE, MANIFEST, process, record
from file_learning.test_storage import (
    INSTALLATION, NOW, OPENED, SAVE, SESSION, Memory, learning_rows, request,
)


class ProjectSaveContractTests(unittest.TestCase):
    def test_contract_exposes_schema_enums_and_checkpoint_type(self):
        contract = (ROOT / "agent-runtime/contracts/evidence.md").read_text()
        requests = (ROOT / "agent-runtime/contracts/requests.md").read_text()
        allowed = OBSERVATION.schema["$defs"]["introduction"]["properties"]["eligibility"]["enum"]
        for value in allowed:
            self.assertIn(f"`{value}`", contract)
        self.assertIn("nonempty string", requests)
        self.assertIn("NOT an object", requests)

    def test_issue_10_shape_rejected_then_introduction_only_save(self):
        store = Memory()
        start = request("start", session_id=SESSION, base_revision=0, purpose="Education")
        lock = process(store, start, INSTALLATION, OPENED)
        base = learning_rows()[0]
        rows = []
        for index, (expression, pos, sense) in enumerate((
            ("rote learning", "noun", "mechanical memorisation"),
            ("prior knowledge", "noun", "knowledge before new learning"),
            ("curriculum", "noun", "educational course of study"),
            ("compulsory", "adjective", "mandatory by regulation"),
            ("vocational", "adjective", "relating to career practical skills"),
        )):
            row = deepcopy(base)
            key = lexical_key(expression, pos, sense)
            row["observation_id"] = str(UUID(int=1100 + index))
            row["payload"].update(knowledge_id=lexical_id("vocabulary", key),
                                  canonical_key=key, expression=expression,
                                  eligibility="ordinary")
            rows.append(row)
        wrong = request("save", session_id=SESSION, base_revision=1, lock_generation=1,
                        save_id=SAVE, observations=rows,
                        checkpoint={"next_action": "Review the five words"})
        with self.assertRaisesRegex(SaveShapeError, "INVALID_OBSERVATION") as caught:
            process(store, wrong, INSTALLATION, NOW)
        details = caught.exception.diagnostics
        self.assertEqual([d["observation_index"] for d in details if d["field"] == "payload.eligibility"],
                         list(range(5)))
        self.assertIn({"field": "checkpoint", "rule": "string_1_to_1000"}, details)
        self.assertEqual(store.head(), lock["commit"])
        self.assertEqual(record(store, store.head(), MANIFEST)["revision"], 1)
        for row in rows:
            row["payload"]["eligibility"] = "targeted"
        bad_checkpoint = request("save", **(wrong["payload"] | {"observations": rows}))
        with self.assertRaisesRegex(SaveShapeError, "INVALID_CHECKPOINT"):
            process(store, bad_checkpoint, INSTALLATION, NOW)
        self.assertEqual(store.head(), lock["commit"])
        corrected = request("save", **(wrong["payload"] | {
            "observations": rows, "checkpoint": "Review the five words",
            "save_id": str(UUID(int=1200)),
        }))
        validate_save_shape(corrected["payload"])
        result = process(store, corrected, INSTALLATION, NOW)
        self.assertEqual(result["status"], "SAVED")
        self.assertEqual(result["receipt"]["counts"], {"introduction": 5})
        self.assertEqual(record(store, result["commit"], ACTIVE), {"session": None})
        self.assertEqual(process(store, corrected, INSTALLATION, NOW), result)
