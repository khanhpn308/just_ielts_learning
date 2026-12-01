"""Real P06 Python composition, fake Auth and database I/O. No secrets/network."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from native_auth import Denied
from native_bootstrap import CLIENT, RESOURCE, _compose, pinned_driver, read_transport
from native_transport import NativeTransport, RestrictedConnection, INGRESS, SAVE, SESSION_POOLER, POOLER_HOST
from test_native_transport import Identity, Driver, INSTALL, SESSION, AUTH, EXP
from native_auth import OWNER

class Auth(Identity):
    _token = "bound"
    def __init__(self):
        self.requests = []
    def _retrieve(self, request):
        self.requests.append(request)
        return {"status": "REJECTED", "code": "INVALID_CURSOR"}
    def profile(self):
        return 0

class Catalog:
    source = {"ref_kind": "corpus", "repository": "fixture", "commit_sha": "0"*40,
              "source_path": "fixture", "source_id": "fixture", "item_id": "fixture",
              "unit_key": "fixture", "verification": "verified"}

class Integration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        ca = Path(self.tmp.name) / "ca"
        ca.write_text("fixture")
        self.auth, self.driver = Auth(), Driver()
        self.transport = NativeTransport(session=self.auth, bearer="bound", installation=INSTALL,
             resource=RESOURCE, client=CLIENT, learning_session=SESSION,
             ingress=RestrictedConnection(INGRESS, "one", ca, connect=self.driver),
             save=RestrictedConnection(SAVE, "two", ca, connect=self.driver))

    def bridge(self):
        return _compose(self.auth, self.transport, SESSION, catalog=Catalog(), corpus=None,
                        opening_checkpoint={"skill": "vocabulary"})

    def test_driver_version(self):
        self.assertTrue(callable(pinned_driver()))
        from psycopg import pq
        self.assertTrue(hasattr(pq.PGconn, 'ssl_in_use'))

    def test_no_lab_environment_and_bound_verifier(self):
        with patch.dict(os.environ, {}, clear=True):
            bridge = self.bridge()
            ingress = bridge._ingress
            self.assertEqual(ingress._connection, (INSTALL, OWNER, SESSION, AUTH, EXP))
            self.assertEqual(ingress._live().key, "Asia/Ho_Chi_Minh")
            self.assertEqual(ingress.submission.call("read", {"session_id": SESSION}), {"status": "OK"})

    def test_pooler_engine_composition_and_write_guard(self):
        self.transport._ingress._mode = self.transport._save._mode = SESSION_POOLER
        bridge = self.bridge()
        self.assertEqual(bridge._ingress._live().key, "Asia/Ho_Chi_Minh")
        self.assertEqual(bridge._ingress.submission.call("read", {"session_id": SESSION}), {"status": "OK"})
        self.assertTrue(all(args["host"] == POOLER_HOST for q, args in self.driver.calls if q == "connect"))
        before = len(self.driver.calls)
        with self.assertRaisesRegex(Denied, "R04_QUALIFICATION_WRITE_DISABLED"):
            bridge._ingress.submission.call("execute", {"session_id": SESSION})
        self.assertEqual(len(self.driver.calls), before)

    def test_readonly_guard_at_all_three_boundaries(self):
        bridge = self.bridge()
        ingress = bridge._ingress
        scope = self.transport._scope()
        for fn, args in ((ingress._authority, ("attest_v1", ingress._connection + ({},))),
                         (ingress._request, (scope, "issue", {})),
                         (ingress.submission.call, ("execute", {"session_id": SESSION})),
                         (ingress.submission.call, ("register", {"session_id": SESSION})),
                         (ingress.submission.call, ("observe", {"session_id": SESSION}))):
            with self.assertRaisesRegex(Denied, "R04_QUALIFICATION_WRITE_DISABLED"):
                fn(*args)
        self.assertEqual(self.driver.calls, [])

    def test_other_learning_session_denied(self):
        with self.assertRaises(Denied):
            self.transport.authority("context_v1", (INSTALL, OWNER, str(uuid4()), AUTH, EXP))
        with self.assertRaises(Denied):
            self.transport.durable(self.transport._scope(), "read", {"session_id": str(uuid4())})
        self.assertEqual(self.driver.calls, [])

    def test_revocation_both_layers(self):
        ingress = self.bridge()._ingress
        self.auth.live = False
        with self.assertRaises(ValueError):
            ingress._live()
        with self.assertRaises(Denied):
            ingress.submission.call("read", {"session_id": SESSION})
        self.assertEqual(self.driver.calls, [])

    def test_model_callback_does_not_expose_actions(self):
        callback = self.bridge().model_callback()
        self.assertEqual(callback({"name": "SAVE_PROGRESS", "scope": {}, "approve": True}), {"status": "REJECTED"})
        self.assertFalse(hasattr(callback, "confirm_save"))

    def test_ambient_libpq_env_rejected(self):
        with patch.dict(os.environ, {"PGSERVICE": "untrusted"}):
            with self.assertRaisesRegex(Denied, "NATIVE_LIBPQ_ENVIRONMENT_DENIED"):
                self.transport.authority("context_v1", (INSTALL, OWNER, SESSION, AUTH, EXP))
        self.assertEqual(self.driver.calls, [])

    def test_read_contract_denies_unknown_operation(self):
        with self.assertRaises((KeyError, ValueError)):
            read_transport(self.auth, "submit_learning_events", {})
        self.assertEqual(self.auth.requests, [])

    def test_health_is_real_profile_call(self):
        with patch.object(self.auth, "profile", wraps=self.auth.profile) as profile:
            self.assertEqual(read_transport(self.auth, "health_check", {}), {"status": "ok"})
            profile.assert_called_once_with()

if __name__ == "__main__":
    unittest.main()
