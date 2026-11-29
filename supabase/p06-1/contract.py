"""P05's committed request schema is the source of truth for MCP discovery."""
import json
from datetime import date
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from jsonschema import Draft202012Validator, FormatChecker

SCHEMAS = Path(__file__).resolve().parents[2] / "docs/learner-state/p05/schemas/v1"
REQUEST = json.loads((SCHEMAS / "request.schema.json").read_text())
RESPONSE = json.loads((SCHEMAS / "response.schema.json").read_text())
VERSION = REQUEST["properties"]["version"]["const"]
FORMAT = FormatChecker()
if not {"date", "date-time", "uuid"} <= FORMAT.checkers.keys():
    raise RuntimeError("required JSON Schema format checkers unavailable")
INNER_LIMIT = 32 * 1024
STRUCTURED_LIMIT = 64 * 1024
OPERATIONS = REQUEST["properties"]["operation"]["enum"]
LOOKUP_LIMITS = {
    "get_item_state": (20, 65536),
    "get_session_summary": (1, 32768),
    "get_my_profile": (1, 16384),
    "get_event_receipt": (1, 16384),
}


def wire(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")


def inline(node, definitions):
    if isinstance(node, list):
        return [inline(item, definitions) for item in node]
    if not isinstance(node, dict):
        return node
    if "$ref" in node:
        prefix = "#/$defs/"
        ref = node["$ref"]
        if not ref.startswith(prefix) or len(node) != 1:
            raise ValueError("unexpected schema reference")
        return inline(definitions[ref[len(prefix):]], definitions)
    return {key: inline(value, definitions) for key, value in node.items()}


def argument_schema(operation, branch):
    rule = inline(branch, REQUEST["$defs"])
    filters = rule["properties"]["filters"]
    for name, value in filters["properties"].items():
        if name.endswith("_id") and "pattern" in value:
            value.update(format="uuid", minLength=36, maxLength=36)
    properties = {"filters": {"type": "object", **filters}}
    if operation not in LOOKUP_LIMITS:
        properties.update({key: REQUEST["properties"][key] for key in ("limit", "large_page", "cursor")})
    schema = {"$schema": REQUEST["$schema"], "type": "object",
              "additionalProperties": False, "properties": properties}
    if "required" in rule:
        schema["required"] = rule["required"]
    if operation not in LOOKUP_LIMITS:
        schema["allOf"] = [REQUEST["allOf"][-1]]
    if operation == "get_learning_roadmap":
        properties["filters"]["allOf"] = [
            {"if": {"required": ["topic_id"]},
             "then": {"required": ["section"], "properties": {"section": {"const": "topics"}}}},
            {"if": {"required": ["section"], "properties": {"section": {"const": "topics"}}},
             "then": {"not": {"required": ["track_id"]}}},
        ]
    return schema


EMPTY = {"$schema": REQUEST["$schema"], "type": "object", "properties": {}, "additionalProperties": False}
ARGUMENTS = {"health_check": EMPTY}
for condition in REQUEST["allOf"]:
    operation = condition["if"]["properties"].get("operation", {}).get("const")
    if operation is not None:
        ARGUMENTS[operation] = argument_schema(operation, condition["then"])
if set(ARGUMENTS) != {*OPERATIONS, "health_check"}:
    raise ValueError("incomplete operation registry")

TOOLS = [
    {"name": name,
     "description": ("Verify the authenticated local connection." if name == "health_check"
                     else name.replace("_", " ").capitalize() + " using the owner-scoped P05 contract."),
     "inputSchema": schema,
     "annotations": {"readOnlyHint": True, "openWorldHint": False}}
    for name, schema in ARGUMENTS.items()
]
for schema in (*ARGUMENTS.values(), REQUEST, RESPONSE):
    Draft202012Validator.check_schema(schema)
ARG_VALIDATORS = {name: Draft202012Validator(schema, format_checker=FORMAT) for name, schema in ARGUMENTS.items()}
REQUEST_VALIDATOR = Draft202012Validator(REQUEST, format_checker=FORMAT)
RESPONSE_VALIDATOR = Draft202012Validator(RESPONSE, format_checker=FORMAT)


def request_for(operation, arguments):
    ARG_VALIDATORS[operation].validate(arguments)
    if operation == "health_check":
        return None
    filters = arguments.get("filters", {})
    if any("\0" in value for value in filters.values() if isinstance(value, str)):
        raise ValueError("invalid filter character")
    if any("\0" in key or len(key.encode("utf-8")) > 1000 for key in filters.get("entry_keys", [])):
        raise ValueError("lexical key byte limit")
    if any(filters.get(name, "") > "9998-12-31" for name in ("from", "to", "as_of")):
        raise ValueError("date outside P05 range")
    if "from" in filters:
        days = (date.fromisoformat(filters["to"]) - date.fromisoformat(filters["from"])).days
        limit = 100 if operation == "get_progress_summary" and filters.get("grain") == "day" else 366
        if not 1 <= days <= limit:
            raise ValueError("date window")
    if "limit" in arguments and type(arguments["limit"]) is not int:
        raise ValueError("integer page limit required")
    if arguments.get("cursor", "").endswith("\n"):
        raise ValueError("invalid cursor")
    document = {**arguments, "version": VERSION, "operation": operation}
    REQUEST_VALIDATOR.validate(document)
    if len(wire(document)) > INNER_LIMIT:
        raise ValueError("inner request byte limit")
    return document


def counts(value, fields):
    return (isinstance(value, dict) and value.keys() == set(fields.split())
            and all(type(count) is int and count >= 0 for count in value.values()))


def valid_meta(op, filters, meta):
    if op == "get_due_reviews":
        return counts(meta, "due overdue") and meta["overdue"] <= meta["due"]
    if op == "get_frequently_forgotten_items":
        return counts(meta, "failed_assessments unique_failed_items")
    if op in {"get_open_errors", "get_recurring_errors", "get_error_history"} and "from" in filters:
        return counts(meta, "excluded_unknown_date_occurrences")
    if op != "get_progress_summary":
        return meta == {}
    if (meta.keys() != {"current_state", "retention", "verified_practice_accuracy", "limitations"}
            or meta["retention"] is not None or meta["verified_practice_accuracy"] is not None
            or meta["limitations"] != ["RETENTION_DEFINITION_PENDING", "VERIFIED_GRADING_UNAVAILABLE",
                                       "SYNTHETIC_CURRICULUM_SCOPE"]):
        return False
    state = meta["current_state"]
    detail = {"valid_on", "mastery", "stages", "units", "topics"}
    if not isinstance(state, dict) or not detail <= state.keys():
        return False
    return (state["valid_on"] == filters["current_as_of"]
            and counts({key: state[key] for key in state.keys() - detail},
                       "scheduled_items due overdue unknown_due unknown_mastery unknown_stage unsupported_schedule_rows")
            and all(counts(state[key], "completed partial no_evidence") for key in ("units", "topics"))
            and all(isinstance(state[key], list) and len(state[key]) == size
                    and all(type(count) is int and count >= 0 for count in state[key])
                    for key, size in (("mastery", 4), ("stages", 6))))


def validate_result(request, data):
    RESPONSE_VALIDATOR.validate(data)
    if data["status"] == "REJECTED":
        return
    op = request["operation"]
    provided = request.get("filters", {})
    expected = dict(provided)
    required_resolved = set()
    if op == "get_due_reviews":
        expected.setdefault("overdue_only", False)
        required_resolved.add("as_of")
    if op in {"list_studied_items", "get_recent_vocabulary"}:
        expected.setdefault("activity", "introductions")
        if "session_id" not in provided and "from" not in provided:
            required_resolved.update(("from", "to"))
    if op == "get_recent_vocabulary":
        expected["kind"] = "vocabulary"
    if op == "get_my_sessions":
        expected.setdefault("status", "candidates")
    if op == "get_learning_roadmap":
        expected.setdefault("section", "tracks")
    if op == "get_progress_summary":
        expected.setdefault("grain", "month")
        required_resolved.add("current_as_of")
    if "period" in provided:
        required_resolved.update(("from", "to"))
    filters = data["filters"]
    dates = required_resolved | ({"from", "to", "as_of"} & filters.keys())
    if (filters.keys() != expected.keys() | required_resolved
            or any(type(filters[key]) is not type(value) or filters[key] != value for key, value in expected.items())
            or any(not FORMAT.conforms(filters[key], "date") or type(filters[key]) is not str for key in dates)
            or not valid_meta(op, filters, data["meta"])):
        raise ValueError("invalid resolved filters or metadata")
    try:
        ZoneInfo(data["timezone"])
    except (ZoneInfoNotFoundError, ValueError) as error:
        raise ValueError("invalid result timezone") from error
    limit, budget = LOOKUP_LIMITS.get(op, (request.get("limit", 10 if op == "get_due_reviews" else 50), 65536))
    size = len(wire(data))
    if (data["operation"] != op or data["limit"] != limit or data["byte_budget"] != budget
            or not data["returned_count"] == len(data["records"]) <= min(limit, data["total_matching"])
            or (data["has_more"] and (not data["records"] or data["total_matching"] <= len(data["records"])))
            or (op in LOOKUP_LIMITS and data["has_more"])
            or (data["next_cursor"] or "").endswith("\n")
            or size > budget):
        raise ValueError("inconsistent P05 result")
    records = data["records"]
    if op == "get_item_state" and sorted(row["entry_key"] for row in records) != sorted(provided["entry_keys"]):
        raise ValueError("unexpected lexical records")
    if op == "get_session_summary" and any(row["session_id"] != provided["session_id"] for row in records):
        raise ValueError("unexpected session")
    if op == "get_event_receipt" and any(row["event_id"] != provided["event_id"] for row in records):
        raise ValueError("unexpected receipt")
    if op == "get_my_profile" and (len(records) != 1 or records[0]["revision"] != data["revision"]
                                    or records[0]["timezone"] != data["timezone"]):
        raise ValueError("inconsistent profile")
