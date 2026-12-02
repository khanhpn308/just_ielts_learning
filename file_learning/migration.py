"""Read-only conversion of a versioned historical export to an auditable baseline."""

from datetime import date
from hashlib import sha256
from pathlib import Path

from file_learning.identity import lexical_key
from file_learning.records import canonical, parse_object, validate_path
from file_learning.storage import fields, require


def optional_date(value):
    if value is not None:
        require(date.fromisoformat(value).isoformat() == value, "INVALID_HISTORICAL_DATE")


def historical_baseline(raw):
    """Preserve historical facts and coverage. Produce no current-policy observations."""
    source = parse_object(raw, max_bytes=32 * 1024 * 1024)
    fields(source, "format export_id historical_policy coverage items events receipts")
    require(source["format"] == "ielts-legacy-export-v1" and source["historical_policy"],
            "INVALID_HISTORICAL_EXPORT")
    require(source["coverage"] in ("complete", "partial", "unknown"), "INVALID_HISTORICAL_COVERAGE")
    identities, ids = {}, set()
    for item in source["items"]:
        fields(item, "kind expression pos sense entry_key historical_id level stage due introduced_date source_refs")
        canonical_key = lexical_key(item["expression"], item["pos"], item["sense"])
        require(canonical_key == item["entry_key"], "HISTORICAL_IDENTITY_MISMATCH")
        key = item["kind"], canonical_key
        require(key not in identities and item["historical_id"] not in ids and bool(item["historical_id"]),
                "DUPLICATE_HISTORICAL_IDENTITY")
        ids.add(item["historical_id"])
        identities[key] = item["historical_id"]
        for field, high in (("level", 3), ("stage", 5)):
            value = item[field]
            require(value is None or type(value) is int and 0 <= value <= high, "INVALID_HISTORICAL_STATE")
        optional_date(item["due"])
        optional_date(item["introduced_date"])
        for reference in item["source_refs"]:
            validate_path(reference["path"])
    event_ids, sequences = set(), []
    for event in source["events"]:
        fields(event, "event_id sequence historical_id checked_local_date policy_version evidence source_refs")
        event_id = event["event_id"]
        require(event_id not in event_ids and event["historical_id"] in ids, "UNRESOLVED_HISTORICAL_EVENT")
        require(type(event["sequence"]) is int and event["sequence"] >= 0, "INVALID_HISTORICAL_SEQUENCE")
        event_ids.add(event_id)
        sequences.append(event["sequence"])
        optional_date(event["checked_local_date"])
        for reference in event["source_refs"]:
            validate_path(reference["path"])
    require(sequences == sorted(set(sequences)), "INVALID_HISTORICAL_SEQUENCE")
    receipt_ids = set()
    for receipt in source["receipts"]:
        fields(receipt, "receipt_id policy_version committed_event_ids")
        require(receipt["receipt_id"] not in receipt_ids, "DUPLICATE_HISTORICAL_RECEIPT")
        receipt_ids.add(receipt["receipt_id"])
        committed = receipt["committed_event_ids"]
        require(len(committed) == len(set(committed)), "DUPLICATE_HISTORICAL_RECEIPT_EVENTS")
        if source["coverage"] == "complete":
            require(set(committed) <= event_ids, "MISSING_HISTORICAL_RECEIPT_EVENT")
    return {
        "format": "ielts-file-historical-baseline-v1",
        "export_sha256": sha256(raw).hexdigest(),
        **{key: source[key] for key in ("export_id", "historical_policy", "coverage", "items", "events", "receipts")},
        "identity_map": [[kind, key, kid] for (kind, key), kid in sorted(identities.items())],
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    with args.source.open("rb") as source_file:
        converted = historical_baseline(source_file.read(32 * 1024 * 1024 + 1))
    with args.destination.open("xb") as destination:
        destination.write(canonical(converted))
