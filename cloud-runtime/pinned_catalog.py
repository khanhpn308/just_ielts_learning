"""Immutable authored pilot catalog for the cloud image.

The allowlist was checked against evidence.PIN. No network, .git, learner
data or arbitrary corpus access. This is a read-only prerequisite, not a
new evidence/consent authority. The existing Catalog still validates semantics.
"""
import hashlib
import json
from pathlib import Path
from types import MappingProxyType

PIN = "6d94fba4447b42eda8d2b9a782525a875258db16"
BLOBS = MappingProxyType({
    "indexes/vocabulary_index.json": "d2d816c4a0a07a6cdd6aff7c489ba5a8e673736c",
    "indexes/library_units.json": "0ffc166a2cbde799a8ae688f8ebb5e10d20dc043",
    "curriculum/tracks.json": "bbd5e88668fea6dbbf9d80b662910059250ab84a",
    "curriculum/topics.json": "2e9bd5571826c5f88d673faab2d10ea272849555",
    "curriculum/units/EVU-ADV.jsonl": "b3434c1ffbe920d79342bc48c080d35daa4b6383",
    "knowledge/vocabulary/topics/education_and_learning.json": "5baf10dc9cec27d77dd0ffc8333576fe48308893",
    "knowledge/vocabulary/exercises/education_and_learning_practice.json": "dc7898e09de9b66caf696611c2d5e396fd3cbcd8",
    "knowledge/vocabulary/answer_keys/education_and_learning_keys.json": "c8a1224673953bf7eadc2272ad544204bc2af50b",
})
MAX_BLOB = 256 * 1024


class CatalogDenied(ValueError):
    pass


def git_blob_id(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw,
                        usedforsecurity=False).hexdigest()


class PinnedBlobs:
    def __init__(self, root, *, allowlist=BLOBS):
        root = Path(root).resolve(strict=True)
        loaded = {}
        for relative, expected in allowlist.items():
            path = root / relative
            if path.resolve(strict=True) != path or not path.is_file():
                raise CatalogDenied("CLOUD_CATALOG_PATH_DENIED")
            with path.open("rb") as stream:
                raw = stream.read(MAX_BLOB + 1)
            if len(raw) > MAX_BLOB or git_blob_id(raw) != expected:
                raise CatalogDenied("CLOUD_CATALOG_BLOB_MISMATCH")
            loaded[relative] = raw
        self._blobs = MappingProxyType(loaded)

    def load(self, path, *, lines=False):
        if not isinstance(path, str) or path not in self._blobs:
            raise CatalogDenied("CLOUD_CATALOG_PATH_DENIED")
        if lines != path.endswith(".jsonl"):
            raise CatalogDenied("CLOUD_CATALOG_FORMAT_DENIED")
        raw = self._blobs[path]
        return [json.loads(line) for line in raw.splitlines()] if lines else json.loads(raw)


def create_catalog(root):
    from evidence import Catalog, PIN as evidence_pin
    if evidence_pin != PIN:
        raise CatalogDenied("CLOUD_CATALOG_PIN_MISMATCH")
    blobs = PinnedBlobs(root)

    class CloudCatalog(Catalog):
        def load(self, path, *, lines=False):
            return blobs.load(path, lines=lines)

        def reading_prompt(self):
            raise CatalogDenied("CLOUD_CATALOG_READING_NOT_QUALIFIED")

    return CloudCatalog(root)


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        raise SystemExit("CLOUD_CATALOG_ROOT_REQUIRED")
    try:
        catalog = create_catalog(sys.argv[1])
        if catalog.source["commit_sha"] != PIN or catalog.source["item_id"] != "VOC-AUTH-EDU-001":
            raise CatalogDenied("CLOUD_CATALOG_SCOPE_DENIED")
    except Exception:
        raise SystemExit("CLOUD_PINNED_CATALOG_DENIED") from None
    print("CLOUD_PINNED_CATALOG_VERIFIED")
