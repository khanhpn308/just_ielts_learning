"""Build-time checks for the isolated cloud catalog; no network or database."""
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pinned_catalog import BLOBS, PIN, CatalogDenied, PinnedBlobs, create_catalog

ROOT = Path(os.environ.get("IELTS_TEST_CATALOG_ROOT", "/app/cloud-catalog"))


class CatalogTests(unittest.TestCase):
    def test_exact_catalog_works_without_git(self):
        with patch("subprocess.run", side_effect=AssertionError("git forbidden")):
            catalog = create_catalog(ROOT)
            self.assertEqual(catalog.source["commit_sha"], PIN)
            self.assertEqual(catalog.source["item_id"], "VOC-AUTH-EDU-001")
            self.assertEqual(catalog.objective_outcome(catalog.expression, "independent"),
                             ("recalled", False))
            with self.assertRaises(CatalogDenied):
                catalog.reading_prompt()

    def test_unlisted_and_wrong_format_denied(self):
        blobs = PinnedBlobs(ROOT)
        for path in ("../etc/passwd", "/etc/passwd", "indexes/skills_index.json"):
            with self.subTest(path=path), self.assertRaises(CatalogDenied):
                blobs.load(path)
        with self.assertRaises(CatalogDenied):
            blobs.load("curriculum/units/EVU-ADV.jsonl")
        with self.assertRaises(CatalogDenied):
            blobs.load("curriculum/topics.json", lines=True)

    def test_tampered_missing_and_symlink_denied(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "catalog"
            for relative in BLOBS:
                destination = root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / relative, destination)
            target = root / "indexes/vocabulary_index.json"
            original = target.read_bytes()
            target.write_bytes(original + b" ")
            with self.assertRaises(CatalogDenied):
                PinnedBlobs(root)
            target.unlink()
            with self.assertRaises((CatalogDenied, FileNotFoundError)):
                PinnedBlobs(root)
            target.symlink_to(ROOT / "indexes/vocabulary_index.json")
            with self.assertRaises(CatalogDenied):
                PinnedBlobs(root)

    def test_verified_bytes_not_reopened(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "catalog"
            for relative in BLOBS:
                destination = root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / relative, destination)
            blobs = PinnedBlobs(root)
            (root / "indexes/vocabulary_index.json").write_bytes(b"{}")
            self.assertIn("VOC-AUTH-EDU-001", blobs.load("indexes/vocabulary_index.json")["entries"])


if __name__ == "__main__":
    unittest.main()
