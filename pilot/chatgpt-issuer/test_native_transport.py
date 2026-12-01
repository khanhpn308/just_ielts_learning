"""Offline transport contract; fake driver, no database or user credentials."""
import tempfile
import unittest
from pathlib import Path
from native_auth import Denied, OWNER
from native_transport import (NativeTransport, RestrictedConnection, HOST, POOLER_HOST, PROJECT_REF,
                              DIRECT, SESSION_POOLER, INGRESS, SAVE, ROLE_CHECK,
                              BACKEND_TLS_CHECK, SESSION_SETTINGS, OPERATOR, OPERATOR_CHECK)

INSTALL = "11111111-1111-4111-8111-111111111111"
AUTH = "22222222-2222-4222-8222-222222222222"
SESSION = "33333333-3333-4333-8333-333333333333"
EXP = 9999999999

class Identity:
    live = True
    def verify(self, bearer):
        if not self.live or bearer != "bound":
            raise Denied("TOKEN_NOT_BOUND")
        return OWNER, AUTH, EXP

class Driver:
    def __init__(self):
        self.calls = []
        self.role = None
        self.wrong = False
        self.fail = False
        self.ssl_in_use = True
        self.backend_ssl = True
        self.correct_db = True
        self.wire_identity = False
        self.pgconn = self
        self.connect_fail = False
    def __call__(self, **kwargs):
        self.calls.append(("connect", kwargs))
        if self.connect_fail:
            raise RuntimeError("fixture connection failure")
        self.role = kwargs["user"] if self.wire_identity else kwargs["user"].split(".")[0]
        return self
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def cursor(self): return self
    def execute(self, query, params):
        self.calls.append((query, params))
        self.query = query
        if self.fail and query not in (ROLE_CHECK, BACKEND_TLS_CHECK, *SESSION_SETTINGS):
            raise RuntimeError("secret diagnostic")
    def fetchone(self):
        if self.query == BACKEND_TLS_CHECK:
            return self.backend_ssl, self.correct_db
        if self.query == ROLE_CHECK:
            return (self.role, self.role, not self.wrong, True, False, True, True, True, True, True)
        if self.query == OPERATOR_CHECK:
            return (self.role, self.role, not self.wrong, True, True, True, True, True)
        if self.query.startswith("insert into ielts_r04_approval.approvals"):
            return (True,)
        return ("Asia/Ho_Chi_Minh",) if "context_v1" in self.query else ({"status": "OK"},)

class Contract(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cert = Path(self.temp.name) / "ca"
        self.cert.write_text("fake CA path fixture")
        self.identity, self.driver = Identity(), Driver()
        self.ingress = RestrictedConnection(INGRESS, "ingress-fixture", self.cert, connect=self.driver)
        self.save = RestrictedConnection(SAVE, "save-fixture", self.cert, connect=self.driver)
        self.transport = NativeTransport(session=self.identity, bearer="bound", installation=INSTALL,
                                         resource="urn:pilot", client="native", ingress=self.ingress, save=self.save)
        self.scope = dict(installation_id=INSTALL, owner_id=OWNER, auth_session_id=AUTH,
                          jwt_expiry=EXP, resource="urn:pilot", client="native")
        self.params = (INSTALL, OWNER, SESSION, AUTH, EXP)

    def test_tls_and_ingress(self):
        self.assertEqual(self.transport.authority("context_v1", self.params), "Asia/Ho_Chi_Minh")
        opts = self.driver.calls[0][1]
        self.assertEqual((opts["host"], opts["port"], opts["sslmode"], opts["user"]),
                         (HOST, 5432, "verify-full", INGRESS))
        self.assertEqual(opts["sslrootcert"], str(self.cert.resolve()))
        self.assertEqual(self.driver.calls[-1][1], self.params)

    def test_save_and_parameter_binding(self):
        self.assertEqual(self.transport.durable(self.scope, "read", {"note": "'; select 1"}), {"status": "OK"})
        self.assertEqual(self.driver.calls[0][1]["user"], SAVE)
        query, params = self.driver.calls[-1]
        self.assertNotIn("select 1", query)
        self.assertIn("select 1", params[2])

    def test_consent(self):
        self.assertEqual(self.transport.consent(self.scope, "snapshot", {}), {"status": "OK"})
        self.assertIn("p064_private", self.driver.calls[-1][0])

    def test_operator_storage_uses_separate_tls_login_and_bound_insert(self):
        from native_first_save_cli import INSERT_APPROVAL, store_approval

        body = {"confirmation": {"id": AUTH}, "grant_id": SESSION}
        connection = RestrictedConnection(OPERATOR, "operator-fixture", self.cert,
                                          connect=self.driver, mode=SESSION_POOLER)
        with self.assertRaisesRegex(Denied, "R04_OPERATOR_CONNECTION_REQUIRED"):
            store_approval(self.save, self.scope, body, 0)
        self.assertEqual(self.driver.calls, [])
        self.driver.wrong = True
        with self.assertRaisesRegex(Denied, "NATIVE_DB_ROLE_MISMATCH"):
            store_approval(connection, self.scope, body, 0)
        self.assertEqual(self.driver.calls[-1][0], OPERATOR_CHECK)
        self.driver.calls.clear()
        self.driver.wrong = False
        store_approval(connection, self.scope, body, 0)
        options = self.driver.calls[0][1]
        self.assertEqual((options["user"], options["sslmode"], options["sslrootcert"]),
                         (f"{OPERATOR}.{PROJECT_REF}", "verify-full", str(self.cert)))
        statement, parameters = self.driver.calls[-1]
        self.assertEqual(statement, INSERT_APPROVAL)
        self.assertEqual(parameters[:2], (AUTH, SESSION))
        self.assertEqual(parameters[-1], 0)

    def test_wrong_scope_and_operation(self):
        for scope, op in ((self.scope | {"owner_id": SESSION}, "read"),
                          (self.scope | {"client": "other"}, "read"), (self.scope, "enable")):
            with self.assertRaises(Denied):
                self.transport.durable(scope, op, {})
        with self.assertRaises(Denied):
            self.transport.authority("arbitrary_sql", self.params)
        with self.assertRaises(Denied):
            self.transport.authority("context_v1", (INSTALL, SESSION, SESSION, AUTH, EXP))
        self.assertEqual(self.driver.calls, [])

    def test_revocation(self):
        self.identity.live = False
        with self.assertRaises(Denied):
            self.transport.durable(self.scope, "read", {})
        self.assertEqual(self.driver.calls, [])

    def test_role_mismatch(self):
        self.driver.wrong = True
        with self.assertRaisesRegex(Denied, "NATIVE_DB_ROLE_MISMATCH"):
            self.transport.authority("context_v1", self.params)
        self.assertEqual(self.driver.calls[-1][0], ROLE_CHECK)
        self.assertEqual(len(self.driver.calls), 6)

    def test_unknown_outcome_sanitized(self):
        self.driver.fail = True
        with self.assertRaisesRegex(OSError, "^NATIVE_DB_UNAVAILABLE_OR_OUTCOME_UNKNOWN$"):
            self.transport.durable(self.scope, "execute", {})

    def test_snapshot_denial_is_not_generic_connection_failure(self):
        class PermissionFailure(Exception):
            sqlstate = "42501"
        original = self.driver.execute
        def execute(query, params):
            if "ielts_p064_private.request_v1" in query:
                raise PermissionFailure()
            return original(query, params)
        self.driver.execute = execute
        with self.assertRaisesRegex(Denied, "^NATIVE_SNAPSHOT_PERMISSION_DENIED$"):
            self.transport.consent(self.scope, "snapshot", {})
        with self.assertRaisesRegex(OSError, "^NATIVE_DB_UNAVAILABLE_OR_OUTCOME_UNKNOWN$"):
            self.transport.consent(self.scope, "issue", {})
        self.driver.connect_fail = True
        with self.assertRaisesRegex(OSError, "^NATIVE_DB_UNAVAILABLE_OR_OUTCOME_UNKNOWN$"):
            self.transport.consent(self.scope, "snapshot", {})

    def test_no_admin_or_same_password(self):
        with self.assertRaises(Denied):
            RestrictedConnection("postgres", "fixture", self.cert, connect=self.driver)
        duplicate = RestrictedConnection(SAVE, "ingress-fixture", self.cert, connect=self.driver)
        with self.assertRaises(Denied):
            NativeTransport(session=self.identity, bearer="bound", installation=INSTALL,
                            resource="urn:pilot", client="native", ingress=self.ingress, save=duplicate)

    def test_missing_ca(self):
        with self.assertRaises(Denied):
            RestrictedConnection(INGRESS, "fixture", self.cert.with_name("missing"), connect=self.driver)

    def pooled(self):
        ingress = RestrictedConnection(INGRESS, "ingress-fixture", self.cert, connect=self.driver, mode=SESSION_POOLER)
        save = RestrictedConnection(SAVE, "save-fixture", self.cert, connect=self.driver, mode=SESSION_POOLER)
        return NativeTransport(session=self.identity, bearer="bound", installation=INSTALL,
                               resource="urn:pilot", client="native", ingress=ingress, save=save)

    def test_session_pooler_endpoints_both_roles(self):
        pooled = self.pooled()
        self.assertEqual(pooled.authority("context_v1", self.params), "Asia/Ho_Chi_Minh")
        self.assertEqual(pooled.durable(self.scope, "read", {}), {"status": "OK"})
        opts = [args for query, args in self.driver.calls if query == "connect"]
        self.assertEqual([o["user"] for o in opts], [f"{INGRESS}.{PROJECT_REF}", f"{SAVE}.{PROJECT_REF}"])
        for o in opts:
            self.assertEqual((o["host"], o["port"], o["dbname"], o["sslmode"], o["ssl_min_protocol_version"]),
                             (POOLER_HOST, 5432, "postgres", "verify-full", "TLSv1.2"))
            self.assertNotIn("options", o)
        queries = [q for q, _ in self.driver.calls]
        self.assertEqual(queries[1:6], [*SESSION_SETTINGS, BACKEND_TLS_CHECK, ROLE_CHECK])

    def test_reject_unknown_mode_and_mixed_mode(self):
        for mode in ("transaction_pooler", "auto", "arbitrary-host", None, []):
            with self.assertRaises(Denied):
                RestrictedConnection(INGRESS, "fixture", self.cert, connect=self.driver, mode=mode)
        with self.assertRaises(Denied):
            NativeTransport(session=self.identity, bearer="bound", installation=INSTALL,
                            resource="urn:pilot", client="native", ingress=self.ingress, save=self.pooled()._save)
        self.assertEqual(self.driver.calls, [])

    def test_no_client_tls_fails_before_sql(self):
        self.driver.ssl_in_use = False
        with self.assertRaisesRegex(Denied, "NATIVE_CLIENT_TLS_REQUIRED"):
            self.pooled().authority("context_v1", self.params)
        self.assertEqual(len(self.driver.calls), 1)

    def test_backend_tls_or_database_failure(self):
        for ssl, db in ((False, True), (True, False), (None, True)):
            self.driver.calls.clear()
            self.driver.backend_ssl, self.driver.correct_db = ssl, db
            with self.assertRaisesRegex(Denied, "NATIVE_BACKEND_TLS_OR_DATABASE_MISMATCH"):
                self.pooled().authority("context_v1", self.params)
            self.assertEqual(self.driver.calls[-1][0], BACKEND_TLS_CHECK)

    def test_pooler_wire_username_is_not_backend_identity(self):
        self.driver.wire_identity = True
        with self.assertRaisesRegex(Denied, "NATIVE_DB_ROLE_MISMATCH"):
            self.pooled().authority("context_v1", self.params)
        self.assertEqual(self.driver.calls[-1][0], ROLE_CHECK)

    def test_failure_does_not_fallback(self):
        self.driver.connect_fail = True
        with self.assertRaises(OSError):
            self.pooled().authority("context_v1", self.params)
        self.assertEqual(len(self.driver.calls), 1)
        self.assertEqual(self.driver.calls[0][1]["host"], POOLER_HOST)

if __name__ == "__main__":
    unittest.main()
