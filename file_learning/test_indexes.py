import unittest

from file_learning.indexes import FAMILIES, Builder, Reader
from file_learning.srs import blank


def item(identifier, *, due="2026-12-01", stage=0, domain="lexical", **fields):
    return {**blank(domain, identifier), "due": due, "stage": stage,
            "knowledge_kind": "vocabulary", "expression": "record",
            "canonical_key": f"record|verb|{identifier}", "topics": ["t"], **fields}


class IndexTests(unittest.TestCase):
    def setUp(self):
        rows = [
            item("a", due="2026-08-01", stage=5),
            item("b", due="2026-12-02", verification="independent"),
            item("c", due="2026-11-29", stage=0),
            item("d", due="2026-12-03", topics=["u"]),
            item("e", due="2026-12-01", defer_until="2026-12-03"),
            item("f", domain="grammar", topics=["u"], due="2026-11-30", phase=1),
        ]
        self.states = {(row["domain"], row["knowledge_id"]): row for row in rows}
        self.builder = Builder(2, 2048)
        self.directories = self.builder.build(self.states)
        self.fetches = []
        self.ref = "a" * 40

        def fetch(path, ref):
            self.assertEqual(ref, self.ref)
            self.fetches.append(path)
            return self.builder.files[path]

        self.reader = Reader(fetch, commit=self.ref, directories=self.directories, byte_cap=2048)

    def test_index_families_boundaries_and_exact_lookup(self):
        self.assertEqual(set(self.directories), set(FAMILIES))
        self.assertTrue(all(len(data) <= 2048 for data in self.builder.files.values()))
        self.assertEqual(self.reader.exact("lexical", "a")["due"], "2026-08-01")
        self.assertIsNone(self.reader.exact("grammar", "a"))
        self.assertLess(len(set(self.fetches)), len(self.builder.files))
        self.assertEqual(self.reader.matches({"by_expression": [["record"]], "by_topic": [["t"]],
                                              "by_level": [["lexical", "0"]]}),
                         [("lexical", identifier) for identifier in "abce"])

    def test_rank_reads_later_pages_and_resumes_same_snapshot(self):
        query = self.reader.ranked("2026-12-02", topic="t", limit=1)
        self.assertEqual([item["id"] for item in query["items"]], ["b"])
        self.assertEqual((query["total"], query["overdue_outside_topic"]), (3, 1))
        after = self.reader.ranked("2026-12-02", topic="t", limit=2, cursor=query["cursor"])
        self.assertEqual([item["id"] for item in after["items"]], ["a", "c"])
        self.assertIsNone(after["cursor"])
        with self.assertRaisesRegex(ValueError, "INVALID_CURSOR"):
            self.reader.ranked("2026-12-03", topic="t", cursor=query["cursor"])

    def test_invalid_file_explicitly_fails(self):
        path = self.directories["by_priority"]["path"]
        self.builder.files[path] += b" "
        with self.assertRaisesRegex(ValueError, "INDEX_DIGEST_INTEGRITY"):
            self.reader.ranked("2026-12-02")

    def test_file_output_deterministic(self):
        replay = Builder(2, 2048)
        self.assertEqual(replay.build(dict(reversed(list(self.states.items())))), self.directories)
        self.assertEqual(replay.files, self.builder.files)
