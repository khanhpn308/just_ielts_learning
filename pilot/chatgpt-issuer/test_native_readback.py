"""Offline readback scope checks; no network or credentials."""
import unittest
from unittest.mock import patch
from uuid import uuid4
from native_auth import Denied
from native_readback import PrivateReadback


class Contract(unittest.TestCase):
    def setUp(self):
        self.session, self.other, self.e1, self.e2 = (str(uuid4()) for _ in range(4))
        self.auth = object()
        self.adapter = PrivateReadback(self.auth, self.session, "pinned-key")

    @patch("native_readback.read_transport", return_value={"status": "OK"})
    def test_exact_reads(self, transport):
        for op, args in [
            ("get_my_profile", {}),
            ("get_session_summary", {"filters": {"session_id": self.session}}),
            ("get_item_state", {"filters": {"entry_keys": ["pinned-key"]}}),
        ]:
            self.assertEqual(self.adapter.call(op, args), {"status": "OK"})
            transport.assert_called_with(self.auth, op, args)

    @patch("native_readback.read_transport")
    def test_deny_unbound_reads(self, transport):
        for op, args in [
            ("get_session_summary", {"filters": {"session_id": self.other}}),
            ("get_item_state", {"filters": {"entry_keys": ["other"]}}),
            ("get_item_state", {"filters": {"entry_keys": ["pinned-key", "other"]}}),
            ("get_my_profile", {"cursor": "anything"}),
            ("get_session_summary", {"filters": {"session_id": self.session}, "limit": 50}),
            ("get_progress_summary", {}),
            ("execute", {}),
            ("get_event_receipt", {"filters": {"event_id": self.e1}}),
        ]:
            with self.assertRaises(Denied):
                self.adapter.call(op, args)
        transport.assert_not_called()

    @patch("native_readback.read_transport", return_value={"status": "OK"})
    def test_exact_two_receipts(self, transport):
        self.adapter.bind_receipts([self.e1, self.e2])
        for event in (self.e1, self.e2):
            args = {"filters": {"event_id": event}}
            self.adapter.call("get_event_receipt", args)
            transport.assert_called_with(self.auth, "get_event_receipt", args)
        with self.assertRaises(Denied):
            self.adapter.call("get_event_receipt", {"filters": {"event_id": self.other}})
        self.assertEqual(transport.call_count, 2)

    def test_binding_once_and_distinct(self):
        with self.assertRaises(Denied):
            self.adapter.bind_receipts([self.e1, self.e1])
        with self.assertRaises(Denied):
            self.adapter.bind_receipts([self.e1])
        self.adapter.bind_receipts([self.e1, self.e2])
        with self.assertRaises(Denied):
            self.adapter.bind_receipts([self.e1, self.other])

    def test_invalid_scope(self):
        with self.assertRaises((Denied, ValueError)):
            PrivateReadback(self.auth, "invalid", "pinned-key")
        with self.assertRaises(Denied):
            PrivateReadback(self.auth, self.session, "")
        with self.assertRaises(Denied):
            PrivateReadback(self.auth, self.session, "x"*1001)


if __name__ == "__main__":
    unittest.main()
