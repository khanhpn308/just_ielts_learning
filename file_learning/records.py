"""Canonical records for the file-based candidate, independent of its transport."""

import json
from datetime import UTC, date, datetime
from hashlib import sha256
from math import isfinite
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from jsonschema import Draft202012Validator, FormatChecker


def canonical(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":"), sort_keys=True).encode("utf-8")


def digest(value):
    return sha256(canonical(value)).hexdigest()


def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("DUPLICATE_JSON_KEY")
    return result


def finite_number(text):
    value = float(text)
    if not isfinite(value):
        raise ValueError("NONFINITE_JSON_NUMBER")
    return value


def parse_object(raw, *, max_bytes):
    """Parse one bounded UTF-8 object. Never echo untrusted record contents."""
    if len(raw) > max_bytes:
        raise ValueError("JSON_BYTE_LIMIT")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys,
                           parse_constant=finite_number, parse_float=finite_number)
        canonical(value)  # Reject unpaired Unicode surrogates, including escaped ones.
    except (ValueError, RecursionError):
        raise ValueError("INVALID_JSON") from None
    if not isinstance(value, dict):
        raise TypeError("EXPECTED_JSON_OBJECT")
    return value


def encode_jsonl(records):
    return b"".join(canonical(record) + b"\n" for record in records)


def parse_jsonl(raw, *, max_bytes, max_records):
    if len(raw) > max_bytes:
        raise ValueError("JSONL_BYTE_LIMIT")
    if not raw:
        return []
    if not raw.endswith(b"\n"):
        raise ValueError("UNTERMINATED_JSONL")
    if raw.count(b"\n") > max_records:
        raise ValueError("JSONL_RECORD_LIMIT")
    return [parse_object(line, max_bytes=max_bytes) for line in raw[:-1].split(b"\n")]


def validate_clock(record):
    try:
        instant = datetime.fromisoformat(record["observed_at"])
        day = date.fromisoformat(record["local_date"])
        if instant.tzinfo != UTC:
            raise ValueError
        actual_local = instant.astimezone(ZoneInfo(record["timezone"]))
    except (ValueError, ZoneInfoNotFoundError, OverflowError):
        raise ValueError("INVALID_OBSERVATION_CLOCK") from None
    offset = record["utc_offset_seconds"]
    if (type(offset) is not int or actual_local.date() != day
            or actual_local.utcoffset().total_seconds() != offset):
        raise ValueError("INCONSISTENT_OBSERVATION_CLOCK")


def validate_path(path):
    if (any(part in ("", ".", "..") for part in path.split("/"))
            or "\\" in path or any(ord(char) < 32 or ord(char) == 127 for char in path)):
        raise ValueError("INVALID_SOURCE_PATH")


_SCHEMA = Path(__file__).parent / "schemas/v1/lexical-assessment.schema.json"
LEXICAL_ASSESSMENT = Draft202012Validator(
    parse_object(_SCHEMA.read_bytes(), max_bytes=16_384), format_checker=FormatChecker(),
)


def validate_lexical_assessment(record):
    """Validate a semantic observation, without regrading it or accepting a schedule."""
    if not LEXICAL_ASSESSMENT.is_valid(record):
        raise ValueError("INVALID_LEXICAL_ASSESSMENT")
    validate_clock(record)
    payload = record["payload"]
    for source in [*record["source_refs"], payload["rubric_ref"]]:
        validate_path(source["repository"])
        validate_path(source["path"])
    if payload["answer"] is not None and not payload["answer"].strip():
        raise ValueError("EMPTY_ASSESSMENT_ANSWER")
