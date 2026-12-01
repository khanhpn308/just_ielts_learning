"""Exact server envelope and separate native scope-denial contract."""
import unittest
from contextlib import redirect_stdout
from io import StringIO
from native_auth import Denied
from native_enrollment_probe import denied, server_snapshot_denied


class NegativeTest(unittest.TestCase):
    def test_exact_server_denial(self):
        with redirect_stdout(StringIO()) as output:
            server_snapshot_denied(lambda: {"status":"DENIED"})
        self.assertIn("DENIED (no data)", output.getvalue())

    def test_reject_every_non_exact_envelope(self):
        for result in ({"status":"OK"}, {"status":"REJECTED","code":"INVALID_REQUEST"},
                       {"status":"DENIED","checkpoint":"private-data"}, {"status":"DENIED","code":None},
                       {"status":"CONFLICT","code":"RETRY_TRANSACTION"}, {}, None):
            with self.subTest(result=result):
                with self.assertRaisesRegex(Denied, "^R04_EXPECTED_SERVER_DENIAL_MISSING$"):
                    server_snapshot_denied(lambda: result)

    def test_transport_failure_is_not_server_envelope(self):
        for exc in (OSError("NATIVE_DB_UNAVAILABLE_OR_OUTCOME_UNKNOWN"),
                    Denied("NATIVE_SNAPSHOT_PERMISSION_DENIED")):
            def unavailable():
                raise exc
            with self.assertRaises(type(exc)):
                server_snapshot_denied(unavailable)

    def test_client_scope_denial(self):
        def reject():
            raise Denied("NATIVE_SCOPE_DENIED")
        denied(reject, "NATIVE_SCOPE_DENIED")
        with self.assertRaisesRegex(Denied, "^R04_EXPECTED_DENIAL_MISSING$"):
            denied(lambda: {"status":"DENIED"}, "NATIVE_SCOPE_DENIED")

if __name__ == "__main__":
    unittest.main()
