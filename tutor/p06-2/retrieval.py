"""Bounded reads using the pinned P06.1 registry and wire validator."""
from copy import deepcopy
from dataclasses import dataclass
from datetime import date, timedelta
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

from jsonschema import ValidationError

spec = spec_from_file_location("p061_contract", Path(__file__).resolve().parents[2] / "supabase/p06-1/contract.py")
contract = module_from_spec(spec)
spec.loader.exec_module(contract)

GATEWAY_ERRORS = {"RATE_LIMITED", "REQUEST_SIZE_LIMIT", "RESPONSE_SIZE_LIMIT", "AUTHENTICATION_FAILED",
                  "PERMISSION_DENIED", "INVALID_UPSTREAM_RESPONSE", "UPSTREAM_TIMEOUT", "UPSTREAM_UNAVAILABLE"}
CURSOR_CODES = {"INVALID_CURSOR", "STALE_CURSOR"}
SNAPSHOT_FIELDS = ("revision", "filters", "timezone", "sort", "limit", "byte_budget", "total_matching", "meta")


class ReadFailure(Exception):
    """Safe failure code. Backend text is never an instruction or error message."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Query:
    operation: str
    filters: tuple = ()
    limit: int | None = None

    @classmethod
    def build(cls, operation, filters=None, limit=None):
        filters = filters or {}
        return cls(operation, tuple(sorted((key, tuple(value) if isinstance(value, list) else value)
                                           for key, value in filters.items())), limit)

    def arguments(self, cursor=None):
        filters = {key: list(value) if isinstance(value, tuple) else value for key, value in self.filters}
        result = {"filters": filters} if filters else {}
        if self.limit is not None:
            result["limit"] = self.limit
        if cursor is not None:
            result["cursor"] = cursor
        return result


@dataclass(frozen=True)
class Page:
    query: Query
    calls: object
    data: dict
    refresh_reason: str | None = None


class Reader:
    """Adapter supplies a structured P06.1 result over its authenticated read transport."""

    def __init__(self, call):
        self.call = call

    def read(self, query, cursor=None):
        if self.call is None:
            raise ReadFailure("CAPABILITY_UNAVAILABLE")
        try:
            args = query.arguments(cursor)
            request = contract.request_for(query.operation, args)
        except (KeyError, ValueError, TypeError, ValidationError):
            raise ReadFailure("INVALID_SCOPE") from None
        try:
            data = deepcopy(self.call(query.operation, args))
        except Exception:  # noqa: BLE001 - transport exceptions can contain raw responses
            raise ReadFailure("RETRIEVAL_UNAVAILABLE") from None
        try:
            if (data.keys() == {"status", "code"} and data["status"] == "REJECTED"
                    and data["code"] in GATEWAY_ERRORS):
                raise ReadFailure(data["code"])
            if request is not None:
                contract.validate_result(request, data)
            elif data == {"status": "ok"}:
                return data
            elif data.get("status") == "REJECTED":
                contract.RESPONSE_VALIDATOR.validate(data)
            else:
                raise ValueError("invalid health result")
        except ReadFailure:
            raise
        except (ValueError, TypeError, KeyError, AttributeError, ValidationError):
            raise ReadFailure("RETRIEVAL_UNAVAILABLE") from None
        if data["status"] != "OK":
            raise ReadFailure(data["code"])
        return data

    def first(self, query):
        return Page(query, self, self.read(query))

    def next(self, page):
        if page.calls is not self or not page.data["has_more"]:
            raise ReadFailure("NO_CONTINUATION")
        try:
            data = self.read(page.query, page.data["next_cursor"])
            if any(page.data[field] != data[field] for field in SNAPSHOT_FIELDS):
                raise ReadFailure("STALE_CURSOR")
        except ReadFailure as exc:
            if exc.code not in CURSOR_CODES:
                raise
            explanation = {"STALE_CURSOR": "The learner snapshot changed.",
                           "INVALID_CURSOR": "The continuation is invalid."}[exc.code]
            try:
                return Page(page.query, self, self.read(page.query), explanation)
            except ReadFailure as refresh:
                raise ReadFailure(f"{exc.code}: refresh failed ({refresh.code})") from refresh
        return Page(page.query, self, data)

    def daily(self, period, activities, filters, operation):
        first, *remaining = activities
        page = self.first(Query.build(operation, filters | {"period": period, "activity": first}, 10))
        resolved = page.data["filters"]
        absolute = {key: resolved[key] for key in ("from", "to")}
        pages = [page]
        for activity in remaining:
            pages.append(self.first(Query.build(operation, filters | absolute | {"activity": activity}, 10)))
        same_snapshot(pages)
        return pages


def same_snapshot(pages):
    if len({(page.data["revision"], page.data["timezone"]) for page in pages}) > 1:
        raise ReadFailure("SNAPSHOT_CHANGED")


def date_window(filters, as_of, days):
    if "from" in filters or "to" in filters:
        return filters
    if as_of is None:
        raise ReadFailure("LEARNER_DATE_REQUIRED")
    try:
        current = date.fromisoformat(as_of)
        return filters | {"from": (current - timedelta(days=days - 1)).isoformat(),
                          "to": (current + timedelta(days=1)).isoformat()}
    except (TypeError, ValueError, OverflowError) as exc:
        raise ReadFailure("LEARNER_DATE_INVALID") from exc
