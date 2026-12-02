import unittest

from jsonschema import Draft202012Validator

from file_learning.records import (
    LEXICAL_ASSESSMENT,
    canonical,
    digest,
    encode_jsonl,
    parse_jsonl,
    parse_object,
    validate_lexical_assessment,
)


def observation(**evidence):
    source = {
        "repository": "example/ielts-synthetic",
        "commit": "a" * 40,
        "path": "knowledge/lexical.jsonl",
        "source_id": "SYN-1",
        "locator": "SYN-1",
    }
    return {
        "schema_version": "file-learning-record-v1",
        "policy_version": "file-learning-policy-v1",
        "kind": "lexical_assessment",
        "observation_id": "00000000-0000-4000-8000-000000000103",
        "session_id": "00000000-0000-4000-8000-000000000101",
        "observed_at": "2024-03-01T02:15:00Z",
        "local_date": "2024-02-29",
        "timezone": "America/New_York",
        "utc_offset_seconds": -18000,
        "source_refs": [source],
        "evidence_status": "observed",
        "payload": {
            "knowledge_id": "SYN-K1",
            "exercise_id": "00000000-0000-4000-8000-000000000104",
            "exercise_kind": "production",
            "rubric_ref": {**source, "path": "rules/lexical.md"},
            "provenance": "tutor_semantic",
            "submission": "answered",
            "answer": "The library should allocate a room for group study.",
            "outcome": "productive",
            "assistance": "none",
            "new_context": True,
            "rationale": "Used allocate to describe assigning a shared space.",
            **evidence,
        },
    }


class RecordTests(unittest.TestCase):
    def test_canonical_round_trip_and_digest(self):
        first = {"z": 1, "a": "từ"}
        second = {"a": "từ", "z": 1}
        self.assertEqual(canonical(first), '{"a":"từ","z":1}'.encode())
        self.assertEqual(digest(first), digest(second))
        self.assertEqual(parse_jsonl(encode_jsonl([first, second]), max_bytes=100, max_records=2),
                         [first, second])

    def test_reject_non_json_and_incomplete_or_oversized_shards(self):
        for raw in (b'{"a":{"z":1,"z":2}}', b'{"n":NaN}', b'{"n":1e999}',
                    b'{"s":"\\ud800"}', b'{}\xff'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_object(raw, max_bytes=100)
        with self.assertRaises(TypeError):
            parse_object(b'[]', max_bytes=100)
        for raw in (b"{}", b"{}\n{}\n", b'{"too_long":true}\n', b"\n"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_jsonl(raw, max_bytes=10, max_records=1)

    def test_accept_different_semantically_assessed_responses(self):
        Draft202012Validator.check_schema(LEXICAL_ASSESSMENT.schema)
        for answer in ("The library should allocate a room for group study.",
                       "They allocate more time to fieldwork than to classroom instruction."):
            with self.subTest(answer=answer):
                validate_lexical_assessment(observation(answer=answer))
        validate_lexical_assessment(observation(exercise_kind="recognition", outcome="assisted",
                                                assistance="options"))
        validate_lexical_assessment(observation(exercise_kind="meaning_recall", outcome="recalled"))
        validate_lexical_assessment(observation(submission="unknown_skip", answer=None, outcome="failed"))

    def test_reject_inconsistent_evidence_or_tutor_supplied_srs(self):
        for evidence in ({"answer": None}, {"answer": " "}, {"submission": "interrupted"},
                         {"assistance": "model_answer"}, {"assistance": "options"},
                         {"new_context": False}, {"outcome": "recalled", "exercise_kind": "recognition"},
                         {"outcome": "assisted"}, {"next_review_date": "2024-03-02"},
                         {"submission": "unknown_skip", "answer": None}):
            with self.subTest(evidence=evidence), self.assertRaises(ValueError):
                validate_lexical_assessment(observation(**evidence))
        record = observation()
        record["source_refs"][0]["path"] = "knowledge/../secret"
        with self.assertRaisesRegex(ValueError, "INVALID_SOURCE_PATH"):
            validate_lexical_assessment(record)

    def test_dst_instant_and_frozen_civil_date(self):
        fall_back = {
            **observation(), "local_date": "2024-11-03", "observed_at": "2024-11-03T05:30:00Z",
            "utc_offset_seconds": -14400,
        }
        validate_lexical_assessment(fall_back)
        second = {**fall_back, "observed_at": "2024-11-03T06:30:00Z"}
        validate_lexical_assessment({**second, "utc_offset_seconds": -18000})
        for change in ({"utc_offset_seconds": -14400}, {"utc_offset_seconds": -18000.0},
                       {"local_date": "2024-11-04"}, {"timezone": "No/SuchZone"},
                       {"observed_at": "2024-W44-7T06:30:00Z"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_lexical_assessment({**second, **change})
