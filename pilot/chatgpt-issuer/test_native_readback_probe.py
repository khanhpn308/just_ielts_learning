"""Offline qualification checks, no credentials or network."""
import unittest
from unittest.mock import patch
from native_auth import Denied
from native_readback_probe import qualify_empty


class Probe(unittest.TestCase):
    def run_probe(self, *, revision=0, receipt=None, found=False, operation_override=None):
        calls=[]
        def read(auth, operation, arguments):
            calls.append((operation,arguments))
            records = {"get_my_profile":[{"revision":0}], "get_session_summary":[],
                       "get_item_state":[{"entry_key":"key","found":found}],
                       "get_event_receipt":[] if receipt is None else receipt}[operation]
            return {"status":"OK","operation":operation_override or operation,"revision":revision,
                    "timezone":"Asia/Ho_Chi_Minh","has_more":False,"records":records}
        with patch("native_readback.read_transport",side_effect=read), patch("native_readback_probe.read_transport",side_effect=read):
            result=qualify_empty(object(),"key")
        return result,calls

    def test_empty(self):
        result,calls=self.run_probe()
        self.assertEqual(len(result),4)
        self.assertEqual(tuple(op for op,_ in calls),result)
        self.assertEqual(calls[2][1],{"filters":{"entry_keys":["key"]}})

    def test_revision_nonzero(self):
        with self.assertRaises(Denied):
            self.run_probe(revision=1)

    def test_existing_item_or_receipt(self):
        for kwargs in ({"found":True},{"receipt":[{}]}):
            with self.assertRaises(Denied):
                self.run_probe(**kwargs)

    def test_wrong_operation(self):
        with self.assertRaises(Denied):
            self.run_probe(operation_override="wrong")


if __name__ == "__main__":
    unittest.main()
