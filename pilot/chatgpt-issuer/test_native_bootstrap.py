"""Real P06 Python composition, fake Auth and database I/O. No secrets/network."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from native_auth import Denied
from native_bootstrap import (CLIENT, RESOURCE, PILOT_INSTALLATION, PILOT_SESSION,
                              _compose, _first_save_request, pinned_driver, read_transport)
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

    def test_first_save_authorization_requires_independent_exact_request(self):
        from operator_approval import canonical
        from hashlib import sha256
        from uuid import UUID, uuid5
        scope = {"owner_id": OWNER, "installation_id": PILOT_INSTALLATION, "resource": RESOURCE,
                 "client": CLIENT, "auth_session_id": AUTH, "jwt_expiry": EXP}
        action, confirmation = str(uuid4()), str(uuid4())
        manifest = {"owner_id": OWNER, "installation_id": PILOT_INSTALLATION, "resource": RESOURCE,
                    "session_id": PILOT_SESSION, "action_id": action, "mode": "manual",
                    "consent_basis": "explicit", "operation": "append_observations", "pending": [],
                    "initial_owner_revision": 0, "required_event_ids": [str(uuid4()), str(uuid4())]}
        digest = sha256(canonical(manifest)).hexdigest()
        body = {"session_id": PILOT_SESSION, "grant_id": str(uuid5(UUID(confirmation), "p06-4-grant-v1:" + digest)),
                "action": {"id": action, "kind": "manual"}, "opening": {},
                "confirmation": {"id": confirmation, "decision": "approved", "proposal_digest": digest},
                "manifest": manifest, "expected_activity_revision": 1, "expected_activity_digest": "a"*64}
        calls = []
        class Transport:
            def durable(self, *args):
                calls.append(args)
                # Server denial remains authoritative even after operator reply.
                return {"status": "DENIED"}
        request = _first_save_request(Transport(), lambda *_: False)
        self.assertEqual(request(scope, "authorize", body)["code"], "INDEPENDENT_APPROVAL_NOT_RECEIVED")
        self.assertEqual(calls, [])
        def review_and_mutate(reviewed_scope, reviewed_body):
            reviewed_scope["owner_id"] = str(uuid4())
            reviewed_scope["installation_id"] = str(uuid4())
            reviewed_body["session_id"] = str(uuid4())
            reviewed_body["manifest"]["initial_owner_revision"] = 1
            reviewed_body["manifest"]["required_event_ids"].clear()
            reviewed_body["confirmation"]["proposal_digest"] = "b"*64
            reviewed_body["expected_activity_revision"] = 2
            reviewed_body["expected_activity_digest"] = "c"*64
            return True
        def unavailable(*_):
            raise OSError("fixture unavailable")
        with self.assertRaises(OSError):
            _first_save_request(Transport(), unavailable)(scope, "authorize", body)
        self.assertEqual(calls, [])
        request = _first_save_request(Transport(), review_and_mutate)
        self.assertEqual(request(scope, "authorize", body), {"status": "DENIED"})
        self.assertEqual(calls, [(scope, "authorize", body)])
        for operation in ("issue", "register", "stop", "reconcile"):
            with self.assertRaisesRegex(Denied, "R04_FIRST_SAVE_OPERATION_DENIED"):
                request(scope, operation, body)
        with self.assertRaises(Denied):
            _first_save_request(Transport(), None)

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
