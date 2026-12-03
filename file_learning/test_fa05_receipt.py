"""Receipt provenance and evidence regressions; synthetic only."""
import unittest
from copy import deepcopy
from datetime import datetime, UTC
from uuid import UUID
from file_learning.records import canonical, encode_jsonl, parse_jsonl
from file_learning.storage import (ACTIVE, CHECKPOINT, MANIFEST, process, record, receipt_path,
                                   _verify_receipt, MAX_FILE)
from file_learning.test_storage import (Memory, INSTALLATION, SESSION, SAVE, OPENED, NOW,
                                       request, learning_rows)

class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.store = Memory()
        self.start = request("start", session_id=SESSION, base_revision=0, purpose="synthetic")
        self.save = request("save", session_id=SESSION, base_revision=1, lock_generation=1,
                            save_id=SAVE, observations=learning_rows(), checkpoint="Review allocate")
        self.lock = process(self.store,self.start,INSTALLATION,OPENED)["commit"]
        self.result = process(self.store,self.save,INSTALLATION,NOW)
        self.head = self.result["commit"]
        self.path = receipt_path(SAVE)

    def test_exact_retry_order_and_bounded_pages(self):
        self.store.read_log.clear()
        self.assertEqual(process(self.store,self.save,INSTALLATION,NOW),self.result)
        self.assertEqual({p for p in self.store.read_log if p.startswith("progress/observations/")},
                         {"progress/observations/000000000001.jsonl"})
        self.assertEqual(self.store.head(),self.head)
        # A legitimate later metadata change must not invalidate an older receipt.
        process(self.store,request("start",session_id=str(UUID(int=7001)),base_revision=2,purpose="Later"),INSTALLATION,NOW)
        later=self.store.head()
        self.assertEqual(process(self.store,self.save,INSTALLATION,NOW),self.result)
        self.assertEqual(self.store.head(),later)

    def test_receipt_fields_and_provenance(self):
        original=deepcopy(self.result["receipt"])
        for k,v in [("installation_id",str(UUID(int=7002))),("session_id",str(UUID(int=7003))),
                    ("save_id",str(UUID(int=7004))),("observations",[str(UUID(int=7005)),original["observations"][1]]),
                    ("observations",list(reversed(original["observations"]))),
                    ("counts",{"introduction":2}),("revision",3),("base_revision",0),
                    ("sequence",3),("checkpoint_digest","0"*64)]:
            with self.subTest(k=k,v=v):
                self.store.snapshots[self.head][self.path]=canonical({**original,k:v})
                with self.assertRaises(ValueError):
                    process(self.store,self.save,INSTALLATION,NOW)
        self.store.snapshots[self.head][self.path]=canonical(original)
        with self.assertRaises(ValueError):
            _verify_receipt(self.store,receipt_path(str(UUID(int=7006))),original,self.save)
        # Even a valid receipt written again later is not a new publication.
        edited=self.store.publish(self.head,{self.path:canonical(original)},"synthetic receipt rewrite")
        with self.assertRaisesRegex(ValueError,"PUBLICATION_UNCERTAIN"):
            process(self.store,self.save,INSTALLATION,NOW)
        self.assertEqual(self.store.head(),edited)

    def test_ledger_tamper_rejected_at_publication_and_later_head(self):
        page="progress/observations/000000000001.jsonl"
        raw=self.store.snapshots[self.head][page]
        rows=parse_jsonl(raw,max_bytes=MAX_FILE,max_records=100)
        rows[1]["payload"]["answer"]="altered answer"
        self.store.snapshots[self.head][page]=encode_jsonl(rows)
        with self.assertRaisesRegex(ValueError,"RECEIPT_LEDGER_MISMATCH"):
            process(self.store,self.save,INSTALLATION,NOW)
        self.store.snapshots[self.head][page]=raw
        later=self.store.publish(self.head,{page:encode_jsonl(rows)},"synthetic ledger edit")
        with self.assertRaisesRegex(ValueError,"RECEIPT_LEDGER_MISMATCH"):
            process(self.store,self.save,INSTALLATION,NOW)
        self.assertEqual(self.store.head(),later)

    def test_close_empty_preserves_previous_checkpoint(self):
        sid=str(UUID(int=7010))
        process(self.store,request("start",session_id=sid,base_revision=2,purpose="Empty"),INSTALLATION,NOW)
        req=request("close_empty",session_id=sid,base_revision=3,lock_generation=3,save_id=str(UUID(int=7011)))
        result=process(self.store,req,INSTALLATION,NOW)
        self.assertEqual(result["status"],"CLOSED_EMPTY")
        self.assertEqual(result["receipt"]["observations"],[])
        self.assertEqual(result["receipt"]["sequence"],2)
        self.assertEqual(record(self.store,result["commit"],CHECKPOINT),record(self.store,self.head,CHECKPOINT))
        self.assertEqual(process(self.store,req,INSTALLATION,NOW),result)
        self.assertEqual(process(self.store,self.save,INSTALLATION,NOW),self.result)

    def test_parent_and_checkpoint_integrity(self):
        for path,update in [(MANIFEST,{"sequence":1}),(ACTIVE,{"session":None})]:
            with self.subTest(path=path):
                raw=self.store.snapshots[self.lock][path]
                obj=record(self.store,self.lock,path)
                self.store.snapshots[self.lock][path]=canonical({**obj,**update})
                with self.assertRaises(ValueError):
                    process(self.store,self.save,INSTALLATION,NOW)
                self.store.snapshots[self.lock][path]=raw
        raw=self.store.snapshots[self.head][CHECKPOINT]
        self.store.snapshots[self.head][CHECKPOINT]=canonical({"checkpoint":None})
        with self.assertRaises(ValueError):
            process(self.store,self.save,INSTALLATION,NOW)
        self.store.snapshots[self.head][CHECKPOINT]=raw
        self.assertEqual(process(self.store,self.save,INSTALLATION,NOW),self.result)
