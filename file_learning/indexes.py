"""Derived, bounded, commit-pinned personal index pages."""

from base64 import urlsafe_b64decode, urlsafe_b64encode
from bisect import bisect_left
from datetime import date
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from itertools import groupby, pairwise
from unicodedata import normalize

from file_learning.records import canonical, digest, parse_object, validate_path
from file_learning.srs import interval, plus

FAMILIES = (
    "by_id", "by_expression", "by_family", "by_topic", "by_skill", "by_due_date",
    "by_decay_date", "by_level", "by_stage", "by_mastered", "by_verification",
    "by_priority", "by_error", "by_session", "by_date", "by_save", "by_defer_until",
)
BYTE_CAP = 128 * 1024
DATE_MIN = "0001-01-01"
TEXT_END = chr(0x10FFFF)


def expression_key(text):
    return " ".join(normalize("NFKC", text).casefold().split())


def priority_inputs(state):
    domain = state["domain"]
    return {
        "id": state["knowledge_id"], "domain": domain, "due": state["due"],
        "interval": interval(state), "phase": state["phase"], "defer": state["defer_until"],
        "topics": state.get("topics", []),
        "error": domain == "error" and state["status"] != "resolved",
        "lapse": state["unresolved_lapse"], "verification": bool(state["verification"]),
        "count": state.get("recurrence_count", state["lapse_count"]),
        "importance": state.get("importance", {}).get("ordinal", 0) if state.get("importance", {}).get("evidence") else 0,
    }


@lru_cache(maxsize=4096)
def _day_ord(iso):
    return date.fromisoformat(iso).toordinal()


@lru_cache(maxsize=8192)
def _neg_overdue_ratio(overdue, current_interval):
    return 0 if overdue == 0 else Fraction(-overdue, current_interval)


def priority(row, as_of):
    overdue = max(0, _day_ord(as_of) - _day_ord(row["due"]))
    category = (
        7 if row["due"] > as_of else
        1 if row["error"] else
        2 if row["lapse"] else
        3 if row["verification"] or (row["domain"] == "error" and overdue) else
        6 if row["phase"] else
        4 if overdue else 5
    )
    return category, _neg_overdue_ratio(overdue, row["interval"]), -row["count"], -row["importance"], row["due"], row["id"]


def state_bucket(domain, knowledge_id):
    return f"{domain}/{sha256(knowledge_id.encode()).hexdigest()[:2]}"


def state_index_key(domain, knowledge_id):
    return [domain, state_bucket(domain, knowledge_id).split("/")[1], knowledge_id]


def state_entries(state, locator):
    domain, kid = state["domain"], state["knowledge_id"]
    yield "by_id", state_index_key(domain, kid), locator
    if state.get("expression"):
        yield "by_expression", [expression_key(state["expression"]), domain, kid], {
            "canonical_key": state["canonical_key"], "kind": state["knowledge_kind"],
        }
    if state.get("family_id"):
        yield "by_family", [state["family_id"], domain, kid], None
    for topic in state.get("topics", []):
        yield "by_topic", [topic, domain, kid], None
    for skill in sorted(set(state.get("skills", [])) | ({state["skill"]} if "skill" in state else set())):
        yield "by_skill", [skill, domain, kid], None
    level = state["status"] if domain == "error" else str(state["level"])
    yield "by_level", [domain, level, kid], None
    if state["due"]:
        metadata = priority_inputs(state)
        yield "by_due_date", [state["due"], domain, kid], None
        yield "by_priority", [state["due"], domain, kid], metadata
        yield "by_stage", [domain, "long" if state["phase"] else "ordinary",
                           str(state["phase"] or state["stage"]), kid], None
    if state["phase"]:
        yield "by_mastered", [domain, str(state["phase"]), kid], None
    if state["verification"]:
        yield "by_verification", [domain, state["verification"], kid], None
    if state["defer_until"]:
        yield "by_defer_until", [state["defer_until"], domain, kid], None
    if domain == "error":
        yield "by_error", ["group", state["skill"], state["classification"], state["status"], kid], None
    elif state["level"] and (cycle := state["cycle"]):
        ordinal = cycle["applied"] + 1
        yield "by_decay_date", [plus(cycle["anchor"], ordinal * cycle["interval"]), domain, kid], {
            "cycle": cycle["id"], "ordinal": ordinal,
        }


def history_entries(entries, receipts):
    for event, locator in entries:
        obs = event["observation_id"]
        day = event.get("effective_date") or event["local_date"]
        yield "by_date", [day, obs], locator
        if session := event.get("session_id"):
            yield "by_session", [session, obs], locator
        if event["kind"] == "error_occurrence":
            payload = event["payload"]
            yield "by_error", ["occurrence", payload["group_id"], day, obs], locator
    for receipt in receipts:
        save = receipt["save_id"]
        yield "by_save", ["save", save], {"path": receipt["path"]}
        for obs in receipt["observations"]:
            yield "by_save", ["observation", obs], {"save_id": save}


class Builder:
    def __init__(self, records_per_page=500, bytes_per_page=BYTE_CAP):
        if records_per_page < 2 or bytes_per_page < 1024:
            raise ValueError("INVALID_PAGE_LIMIT")
        self.records_per_page = records_per_page
        self.bytes_per_page = bytes_per_page
        self.files = {}
        self.removed = set()

    def _store(self, prefix, rows, leaf):
        data = canonical({"rows" if leaf else "children": rows})
        content = sha256(data).hexdigest()
        path = f"{prefix}/{content}.json"
        self.files[path] = data
        first, last, count = ((rows[0][0], rows[-1][0], len(rows)) if leaf else (
            rows[0]["first"], rows[-1]["last"], sum(row["count"] for row in rows),
        ))
        return {"path": path, "sha256": content, "first": first, "last": last, "count": count}

    def _pack(self, prefix, rows, leaf):
        size = len(b'{"children":[]}')
        batch = []
        for row in rows:
            added = len(canonical(row)) + 1
            if size + added > self.bytes_per_page or len(batch) >= self.records_per_page:
                if not batch:
                    raise ValueError("INDEX_ENTRY_TOO_LARGE")
                yield self._store(prefix, batch, leaf)
                batch = []
                size = len(b'{"children":[]}')
            if size + added > self.bytes_per_page:
                raise ValueError("INDEX_ENTRY_TOO_LARGE")
            batch.append(row)
            size += added
        if batch:
            yield self._store(prefix, batch, leaf)

    def tree(self, prefix, rows):
        ordered = sorted(rows, key=lambda row: row[0])
        if any(a[0] == b[0] for a, b in pairwise(ordered)):
            raise ValueError("DUPLICATE_INDEX_KEY")
        return self._root(prefix, list(self._pack(prefix, ordered, True)))

    def _root(self, prefix, pages):
        while len(pages) > 1:
            parents = list(self._pack(prefix, pages, False))
            if len(parents) >= len(pages):
                raise ValueError("INDEX_DIRECTORY_LIMIT")
            pages = parents
        return pages[0] if pages else None

    def update(self, reader, prefix, ref, edits):
        """Replace a bounded set of keys, reusing untouched pages in the pinned tree."""
        if not edits:
            return ref
        if ref is None:
            return self.tree(prefix, [(list(key), value) for key, (keep, value) in edits.items() if keep])
        pages = self._edit(reader, prefix, ref, edits)
        return self._root(prefix, pages)

    def _edit(self, reader, prefix, ref, edits):
        self.removed.add(ref["path"])
        leaf, rows = reader.page(ref)
        if leaf:
            merged = {tuple(key): value for key, value in rows}
            for key, (keep, value) in edits.items():
                if keep:
                    merged[key] = value
                else:
                    del merged[key]
            return list(self._pack(prefix, [(list(key), value) for key, value in sorted(merged.items())], True))
        per_child = [{} for _ in rows]
        ends = [tuple(child["last"]) for child in rows]
        for key, edit in edits.items():
            index = min(bisect_left(ends, key), len(rows) - 1)
            per_child[index][key] = edit
        children = []
        for child, changes in zip(rows, per_child, strict=True):
            children.extend(self._edit(reader, prefix, child, changes) if changes else [child])
        return list(self._pack(prefix, children, False))

    def build(self, states, history=(), receipts=()):
        memberships = {family: [] for family in FAMILIES}
        prefixes = lambda key: state_bucket(*key)
        for bucket, group in groupby(sorted(states, key=prefixes), key=prefixes):
            keys = list(group)
            tree = self.tree(f"progress/state/{bucket}", [
                ([kid], {key: value for key, value in states[domain, kid].items() if key != "days"})
                for domain, kid in keys
            ])
            self.files[f"progress/state-roots/{bucket}.json"] = canonical(tree)
            for key in keys:
                for family, index_key, value in state_entries(states[key], tree):
                    memberships[family].append((index_key, value))
        for family, index_key, value in history_entries(history, receipts):
            memberships[family].append((index_key, value))
        return {family: self.tree(f"progress/indexes/{family}", entries)
                for family, entries in memberships.items()}


class Reader:
    def __init__(self, fetch, *, commit, directories, byte_cap=BYTE_CAP):
        if len(commit) != 40 or any(char not in "0123456789abcdef" for char in commit):
            raise ValueError("SNAPSHOT_REF_REQUIRED")
        self.fetch = fetch
        self.commit = commit
        self.directories = directories
        self.byte_cap = byte_cap
        self.cached = {}

    def _entry(self, ref):
        path = ref["path"]
        cached = self.cached.get(path)
        if cached is not None:
            leaf, rows, keys, sha, first, last, count = cached
            if (ref["sha256"] != sha or ref["first"] != first
                    or ref["last"] != last or ref["count"] != count):
                raise ValueError("INDEX_RANGE_INTEGRITY")
            return leaf, rows, keys
        validate_path(path)
        if not path.startswith(("progress/indexes/", "progress/state/")):
            raise ValueError("INDEX_PATH_INTEGRITY")
        sha = ref["sha256"]
        if not path.endswith(f"/{sha}.json"):
            raise ValueError("INDEX_PATH_INTEGRITY")
        raw = self.fetch(path, self.commit)
        if raw is None or sha256(raw).hexdigest() != sha:
            raise ValueError("INDEX_DIGEST_INTEGRITY")
        page = parse_object(raw, max_bytes=self.byte_cap)
        leaf = "rows" in page
        rows = page["rows" if leaf else "children"]
        intervals = [(row[0], row[0]) if leaf else (row["first"], row["last"]) for row in rows]
        count = len(rows) if leaf else sum(row["count"] for row in rows)
        if (not rows or any(first > last for first, last in intervals)
                or any(a[1] >= b[0] for a, b in pairwise(intervals))
                or ref["first"] != intervals[0][0] or ref["last"] != intervals[-1][1]
                or ref["count"] != count
                or (not leaf and any(row["count"] <= 0 for row in rows))):
            raise ValueError("INDEX_RANGE_INTEGRITY")
        keys = [row[0] for row in rows] if leaf else [row["last"] for row in rows]
        self.cached[path] = (leaf, rows, keys, sha, intervals[0][0], intervals[-1][1], count)
        return leaf, rows, keys

    def page(self, ref):
        leaf, rows, _ = self._entry(ref)
        return leaf, rows

    def walk(self, ref, lower=None, upper=None):
        if ref is None or (lower is not None and ref["last"] < lower) or (
            upper is not None and ref["first"] > upper
        ):
            return
        leaf, rows, keys = self._entry(ref)
        start = bisect_left(keys, lower) if lower is not None else 0
        if leaf:
            for idx in range(start, len(rows)):
                key, value = rows[idx]
                if upper is not None and key > upper:
                    break
                yield key, value
        else:
            for idx in range(start, len(rows)):
                child = rows[idx]
                if upper is not None and child["first"] > upper:
                    break
                yield from self.walk(child, lower, upper)

    def select(self, family, lower=None, upper=None):
        return self.walk(self.directories[family], lower, upper)

    def state_ref(self, domain, kid):
        for key in (state_index_key(domain, kid), [domain, kid]):
            match = next(self.select("by_id", key, key), None)
            if match is not None:
                return match[1]
        return None

    def exact(self, domain, kid):
        ref = self.state_ref(domain, kid)
        if ref is None:
            return None
        item = next(self.walk(ref, [kid], [kid]), None)
        if item is None or item[1]["domain"] != domain or item[1]["knowledge_id"] != kid:
            raise ValueError("INDEX_LOCATOR_INTEGRITY")
        return item[1]

    def matches(self, filters):
        """Exact intersection of bounded prefix scans; never fuzzy merge meanings."""
        result = None
        for family, prefixes in filters.items():
            found = set()
            for prefix in prefixes:
                for key, _ in self.select(family, prefix, [*prefix, TEXT_END]):
                    if family in ("by_topic", "by_family", "by_skill", "by_expression"):
                        found.add(tuple(key[-2:]))
                    elif family in ("by_level", "by_stage", "by_mastered", "by_verification"):
                        found.add((key[0], key[-1]))
                    else:
                        raise ValueError("UNSUPPORTED_COMPOUND_FILTER")
            result = found if result is None else result & found
        return sorted(result or [])

    def ranked(self, as_of, *, topic=None, include_early=False, override_defer=False, limit=20, cursor=None):
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("INVALID_PAGE_SIZE")
        date.fromisoformat(as_of)
        query = digest([self.commit, as_of, topic, include_early, override_defer])
        offset = read_cursor(cursor, query)
        upper = None if include_early else [as_of, TEXT_END]
        candidates, outside = [], 0
        for _, row in self.select("by_priority", [DATE_MIN], upper):
            if row["defer"] and row["defer"] > as_of and not override_defer:
                continue
            if topic and topic not in row["topics"]:
                outside += row["due"] < as_of
                continue
            candidates.append(row)
        candidates.sort(key=lambda row: priority(row, as_of))
        selected = candidates[offset:offset + limit]
        after = offset + len(selected)
        return {"commit": self.commit, "complete": True, "overdue_outside_topic": outside,
                "total": len(candidates), "items": selected,
                "cursor": encode_cursor(query, after) if after < len(candidates) else None}


def encode_cursor(query, offset):
    return urlsafe_b64encode(canonical({"query": query, "offset": offset})).decode("ascii")


def read_cursor(cursor, query):
    if cursor is None:
        return 0
    try:
        if len(cursor) > 512:
            raise ValueError
        data = parse_object(urlsafe_b64decode(cursor), max_bytes=256)
        if (set(data) != {"query", "offset"} or data["query"] != query
                or type(data["offset"]) is not int or data["offset"] < 0
                or cursor != encode_cursor(query, data["offset"])):
            raise ValueError
        return data["offset"]
    except (ValueError, TypeError):
        raise ValueError("INVALID_CURSOR") from None
