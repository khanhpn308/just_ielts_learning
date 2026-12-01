import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import preflight as p

class Checks(unittest.TestCase):
    def setUp(self):
        self.ref = "a" * 20
        self.cfg = dict(project_ref=self.ref, supabase_url="https://" + self.ref + ".supabase.co",
                        client="chatgpt", migration_history="blank")
    def test_valid_config(self):
        self.assertEqual(p.config_errors(self.cfg), [])
    def test_blank_template(self):
        cfg = json.loads((p.ROOT / "release/portable/installation.example.json").read_text())
        self.assertTrue(p.config_errors(cfg))
    def test_non_object(self):
        self.assertTrue(p.config_errors([]))
    def test_unknown_field(self):
        self.assertTrue(p.config_errors(dict(self.cfg, extra="placeholder")))
    def test_cross_project(self):
        self.assertTrue(p.config_errors(dict(self.cfg, supabase_url="https://"+"b"*20+".supabase.co")))
    def test_untrusted_url(self):
        for url in ("http://example.com", self.cfg["supabase_url"]+"/", "https://example.com"):
            self.assertTrue(p.config_errors(dict(self.cfg, supabase_url=url)))
    def test_bad_client_and_history(self):
        self.assertEqual(len(p.config_errors(dict(self.cfg, client="other", migration_history="bad"))), 2)
    def test_source_inventory(self):
        self.assertEqual(p.source_errors(p.ROOT), [])
    def test_missing_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(p.source_errors(Path(tmp)))
    def test_hosted_never_reports_ready(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "installation.json"
            cfg.write_text(json.dumps(self.cfg))
            with patch.object(p, "connectivity") as network, contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(p.main(["--mode", "hosted-plan", "--config", str(cfg)]), 3)
                network.assert_not_called()
    def test_invalid_config_prevents_network(self):
        with patch.object(p, "connectivity") as network, contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(p.main(["--mode", "hosted-plan", "--connectivity"]), 2)
            network.assert_not_called()
    def test_connectivity_opt_in_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "installation.json"
            cfg.write_text(json.dumps(self.cfg))
            with patch.object(p, "connectivity", return_value=False), contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(p.main(["--mode", "hosted-plan", "--config", str(cfg), "--connectivity"]), 2)

if __name__ == "__main__":
    unittest.main()
