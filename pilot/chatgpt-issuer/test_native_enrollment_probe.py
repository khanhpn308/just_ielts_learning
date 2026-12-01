"""Enrollment probe must not accept a normal return as a SQL permission denial."""
import unittest
from contextlib import redirect_stdout
from io import StringIO
from native_auth import Denied
from native_enrollment_probe import denied

class NegativeTest(unittest.TestCase):
    def test_sql_denial(self):
        def reject():
            raise Denied("NATIVE_SNAPSHOT_PERMISSION_DENIED")
        denied(reject, "NATIVE_SNAPSHOT_PERMISSION_DENIED")

    def test_json_denial_not_pass(self):
        with redirect_stdout(StringIO()) as output:
            with self.assertRaisesRegex(Denied, "R04_EXPECTED_DENIAL_MISSING"):
                denied(lambda: {"status":"REJECTED","code":"INVALID_REQUEST"}, "NATIVE_SNAPSHOT_PERMISSION_DENIED")
        self.assertIn("REJECTED INVALID_REQUEST", output.getvalue())

    def test_success_never_passes_and_no_data_printed(self):
        with redirect_stdout(StringIO()) as output:
            with self.assertRaisesRegex(Denied, "R04_EXPECTED_DENIAL_MISSING"):
                denied(lambda: {"status":"OK","checkpoint":"private-data"}, "NATIVE_SNAPSHOT_PERMISSION_DENIED")
        self.assertIn("OK NONE", output.getvalue())
        self.assertNotIn("private-data", output.getvalue())

    def test_generic_failure_not_permission(self):
        def unavailable():
            raise OSError("NATIVE_DB_UNAVAILABLE_OR_OUTCOME_UNKNOWN")
        with self.assertRaises(OSError):
            denied(unavailable, "NATIVE_SNAPSHOT_PERMISSION_DENIED")

if __name__ == "__main__":
    unittest.main()
