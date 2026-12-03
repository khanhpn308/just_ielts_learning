"""Conservative identity review of installed lexical/grammar material, never migration."""
import re
from collections import Counter
from file_learning.records import canonical, digest, parse_object, parse_jsonl
from file_learning.identity import lexical_key

TOPIC = re.compile(r"knowledge/([^/]+)/topics/[^/]+\.json")
UNIT = re.compile(r"library/private/knowledge/vocabulary/by-unit/([^/]+)/[^/]+\.jsonl")
KINDS = {"vocabulary": ("items", "item_id"), "collocations": ("collocations", "collocation_id"),
         "paraphrases": ("paraphrases", "paraphrase_id"), "grammar": ("patterns", "pattern_id")}
MAX_BYTES = 4_000_000


def kind_for(path):
    match = TOPIC.fullmatch(path) or UNIT.fullmatch(path)
    if match:
        if match[1] not in KINDS:
            raise ValueError("IDENTITY_FORMAT_REVIEW_REQUIRED")
        return match[1]
    # A new layout under these identity-bearing roots must be reviewed explicitly.
    if (path.startswith("library/private/knowledge/vocabulary/by-unit/")
            or re.match(r"knowledge/[^/]+/topics/", path)):
        raise ValueError("IDENTITY_FORMAT_REVIEW_REQUIRED")
    return None


def inventory(path, raw):
    """Map stable source identifiers to identity-critical fields, not example text."""
    kind = kind_for(path)
    if kind is None or raw is None:
        return {}
    array, id_field = KINDS[kind]
    if UNIT.fullmatch(path):
        rows = parse_jsonl(raw, max_bytes=MAX_BYTES, max_records=50000)
    else:
        doc = parse_object(raw, max_bytes=MAX_BYTES)
        rows = doc.get(array)
        if not isinstance(rows, list) or ("item_count" in doc and doc["item_count"] != len(rows)):
            raise ValueError("IDENTITY_FORMAT_REVIEW_REQUIRED")
    out = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("IDENTITY_FORMAT_REVIEW_REQUIRED")
        ident = row.get(id_field)
        fields = {}
        if kind == "vocabulary":
            if not isinstance(row.get("expression"), str) or not row["expression"].strip():
                raise ValueError("IDENTITY_FORMAT_REVIEW_REQUIRED")
            if TOPIC.fullmatch(path):
                # Authored targets must match the learner identity allocation contract.
                try:
                    fields["lexical_key"] = lexical_key(row["expression"], row["pos"], row["sense_key"])
                except (KeyError, ValueError, TypeError, AttributeError, RuntimeError):
                    raise ValueError("IDENTITY_FORMAT_REVIEW_REQUIRED") from None
            # Imported source records may have empty POS or other legacy fields.
            # Preserve their literal identity bindings; never allocate or repair a
            # learner key from these records. Changes to blank fields also block.
            names = ("expression", "pos", "sense_key", "entry_key", "meaning_en", "meaning_vi",
                     "family_id", "knowledge_id")
        elif kind == "collocations":
            names = ("expression", "collocation_type", "components", "meaning_en", "meaning_vi",
                     "semantic_distinctions", "headword", "pos", "sense_key", "knowledge_id")
            if not isinstance(row.get("expression"), str) or not row["expression"].strip():
                raise ValueError("IDENTITY_FORMAT_REVIEW_REQUIRED")
        elif kind == "paraphrases":
            names = ("original_expression", "meaning_en", "meaning_vi", "paraphrase_type",
                     "interchangeability_scope", "pos", "sense_key", "knowledge_id")
            variants = row.get("paraphrase_variants")
            if (not isinstance(row.get("original_expression"), str)
                    or not row["original_expression"].strip() or not isinstance(variants, list)):
                raise ValueError("IDENTITY_FORMAT_REVIEW_REQUIRED")
            # Variants can be strings or structured source records. Canonicalize each
            # whole variant conservatively, and permit additions without losing old variants.
            fields["variants"] = sorted({canonical(v).decode() for v in variants})
        else:
            names = ("expression", "pattern", "pattern_type", "meaning_en", "meaning_vi", "knowledge_id")
            if not any(isinstance(row.get(k), str) and row[k].strip() for k in ("pattern", "expression")):
                raise ValueError("IDENTITY_FORMAT_REVIEW_REQUIRED")
            if TOPIC.fullmatch(path) and ident is None:
                # Authored grammar projections have one item_id with multiple patterns.
                # A changed pattern is an old binding removal, even for the same item_id.
                item, pattern = row.get("item_id"), row.get("pattern")
                if not isinstance(item, str) or not item.strip() or not isinstance(pattern, str) or not pattern.strip():
                    raise ValueError("IDENTITY_FORMAT_REVIEW_REQUIRED")
                ident = canonical([item, pattern]).decode()
        if not isinstance(ident, str) or not ident.strip() or len(ident.encode()) > 1024 or ident in out:
            raise ValueError("IDENTITY_FORMAT_REVIEW_REQUIRED")
        fields.update({k: row[k] for k in names if k in row})
        out[ident] = fields
    return out


def review(changed, read_old, read_new):
    """Review actual installed bindings per file; a move/removal requires review too."""
    events, deleted, reviewed = [], [], 0
    for path, blob in sorted(changed.items()):
        if blob is None:
            deleted.append(path)
        if kind_for(path) is None:
            continue
        reviewed += 1
        old = inventory(path, read_old(path))
        new = inventory(path, read_new(path) if blob is not None else None)
        for ident in sorted(old.keys() - new.keys()):
            events.append({"path": path, "source_id": ident, "change": "removed"})
        for ident in sorted(new.keys() - old.keys()):
            events.append({"path": path, "source_id": ident, "change": "added"})
        for ident in sorted(old.keys() & new.keys()):
            before, after = old[ident], new[ident]
            fields = [k for k in sorted(before.keys() | after.keys()) if (k not in before or k not in after or before[k] != after[k])
                      and not (k == "variants" and set(before.get(k, [])) <= set(after.get(k, [])))]
            if fields:
                events.append({"path": path, "source_id": ident, "change": "identity_changed", "fields": fields})
    counts = Counter(e["change"] for e in events)
    # Bounded issue output. Full event list hash binds the review to the pinned pair.
    # Show dangerous changes before benign additions; never include definitions/answers.
    ranked = sorted(events, key=lambda e: (e["change"] == "added", e["path"], e["source_id"]))
    def bounded(rows):
        sample = []
        for row in rows[:20]:
            if len(canonical([*sample, row])) > 10000:
                break
            sample.append(row)
        return sample
    sample_events, sample_deleted = bounded(ranked), bounded(deleted)
    return {"reviewed_files": reviewed, "added": counts["added"], "removed": counts["removed"],
            "identity_changed": counts["identity_changed"], "deleted_files": len(deleted),
            "review_required": bool(counts["removed"] or counts["identity_changed"]),
            "event_digest": digest(events), "deleted_paths_digest": digest(deleted),
            "sample_events": sample_events, "sample_deleted_paths": sample_deleted,
            "events_truncated": len(events) > len(sample_events),
            "deleted_paths_truncated": len(deleted) > len(sample_deleted)}
