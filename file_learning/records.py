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
        if b"\\ud" in raw or b"\\uD" in raw:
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


SCHEMAS = Path(__file__).parent / "schemas/v1"


def schema_validator(name):
    return Draft202012Validator(
        parse_object((SCHEMAS / f"{name}.schema.json").read_bytes(), max_bytes=131_072),
        format_checker=FormatChecker(),
    )


OBSERVATION = schema_validator("observation")
METADATA = schema_validator("state-metadata")
STATE_DOCUMENTS = {
    kind: METADATA.evolve(schema={**METADATA.schema, "$ref": f"#/$defs/{kind}"})
    for kind in METADATA.schema["$defs"] if kind in ("manifest", "profile", "receipt")
}
LEXICAL_ASSESSMENT = OBSERVATION


class SaveShapeError(ValueError):
    """Bounded, non-sensitive diagnostics for a rejected request."""

    def __init__(self, code, diagnostics):
        super().__init__(code)
        self.diagnostics = diagnostics


def observation_diagnostics(record, index):
    # Paths are schema-controlled. Never include submitted values, error.message,
    # exception text or arbitrary property names in an issue comment.
    fields = {
        "schema_version", "policy_version", "observation_id", "session_id",
        "kind", "observed_at", "local_date", "timezone", "utc_offset_seconds",
        "source_refs", "evidence_status", "payload", "repository", "commit",
        "path", "source_id", "locator", "domain", "knowledge_id", "knowledge_kind",
        "canonical_key", "expression", "topics", "eligibility", "skills", "family_id",
        "exercise_id", "exercise_kind", "rubric_ref", "provenance", "submission",
        "answer", "outcome", "assistance", "new_context", "rationale", "group_id",
        "skill", "classification", "target", "correction", "explanation",
        "attempt_id", "knowledge_ids", "mode", "score", "modality", "task_id",
        "submitted_scope", "limitations", "evidence", "type", "value", "maximum",
    }
    for error in OBSERVATION.iter_errors(record):
        path = ".".join(str(part) if isinstance(part, int) or part in fields
                        else "?" for part in error.absolute_path) or "$"
        detail = {"observation_index": index, "field": path, "rule": error.validator}
        if error.validator == "enum":
            detail["allowed"] = error.validator_value
        elif error.validator in ("type", "const"):
            detail["expected"] = error.validator_value
        yield detail


def validate_save_shape(payload):
    """Check all submitted record shapes before source reads or publication."""
    rows = payload.get("observations")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 500:
        raise SaveShapeError("EMPTY_OR_OVERSIZED_SAVE", [
            {"field": "observations", "rule": "array_1_to_500"}])
    diagnostics = []
    invalid_observation = False
    for index, row in enumerate(rows):
        for detail in observation_diagnostics(row, index):
            invalid_observation = True
            if len(diagnostics) < 15:
                diagnostics.append(detail)
            else:
                break
        if len(diagnostics) >= 15:
            break
    checkpoint = payload.get("checkpoint")
    if not isinstance(checkpoint, str) or not 1 <= len(checkpoint.strip()) <= 1000:
        diagnostics.append({"field": "checkpoint", "rule": "string_1_to_1000"})
    if diagnostics:
        raise SaveShapeError("INVALID_OBSERVATION" if invalid_observation else
                             "INVALID_CHECKPOINT", diagnostics)


def validate_observation(record):
    """Validate semantic evidence, pinned sources and the frozen civil clock."""
    if not OBSERVATION.is_valid(record):
        raise ValueError("INVALID_OBSERVATION")
    validate_clock(record)
    payload = record["payload"]
    sources = list(record["source_refs"])
    if source := payload.get("rubric_ref"):
        sources.append(source)
    for source in sources:
        validate_path(source["repository"])
        validate_path(source["path"])
    kind = record["kind"]
    if kind == "practice_attempt":
        validate_score(payload)
    if kind == "lexical_assessment" and payload["answer"] is not None and not payload["answer"].strip():
        raise ValueError("EMPTY_ASSESSMENT_ANSWER")
    if kind == "session" and ((payload["duration_minutes"] is None)
                              != (payload["duration_provenance"] is None)):
        raise ValueError("INCONSISTENT_DURATION")
    if kind == "introduction" and ((payload["domain"] == "grammar")
                                   != (payload["knowledge_kind"] == "grammar")):
        raise ValueError("INCONSISTENT_KNOWLEDGE_DOMAIN")


def validate_score(payload):
    score = payload["score"]
    modality = payload["modality"]
    if score is None:
        return
    objective = (payload["rubric_ref"] and payload["skill"] in ("reading", "listening")
                 and (payload["skill"] == "reading" or modality in ("audio", "mixed")))
    if (score["value"] > score["maximum"]
            or (score["type"] == "official") != (modality == "official_result")
            or score["type"] == "objective_practice" and not objective):
        raise ValueError("INCONSISTENT_SCORE_PROVENANCE")


def validate_lexical_assessment(record):
    if record.get("kind") != "lexical_assessment":
        raise ValueError("INVALID_LEXICAL_ASSESSMENT")
    validate_observation(record)
