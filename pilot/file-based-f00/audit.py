"""Measure exact GitHub-side retrieval for a completed synthetic fixture."""

import argparse
from math import ceil
from time import monotonic

from engine import BRANCH, OVERVIEW, PREFIX, GitHub, canonical, parse, sha


def audit(source, state):
    started = monotonic()
    git = GitHub()
    head = git.head()
    rows = []
    cache = {}

    def fetch(commit, path, category, reason):
        key = commit, path
        repeated = key in cache
        if not repeated:
            raw = git.read(commit, path)
            cache[key] = raw
        raw = cache[key]
        rows.append({"commit": commit, "path": path, "category": category, "reason": reason,
                     "bytes": len(raw), "estimated_tokens": ceil(len(raw.decode()) / 4),
                     "cached": repeated})
        return raw

    fetch(source, "runtime/entry.md", "instruction", "F00 operational rules")
    views = {name: parse(fetch(state, PREFIX + name, "learner_data", "bounded overview"))
             for name in OVERVIEW}
    checkpoint = views["checkpoint.json"]
    item = checkpoint["item"]
    prompts = parse(fetch(source, "runtime/prompts.json", "content", "synthetic exercise prompt"))
    assert item in prompts
    receipt = parse(fetch(state, checkpoint["receipt"], "evidence", "verify acknowledged save"))
    assert receipt["session_id"] == checkpoint["session_id"]
    assert receipt["save_id"] == checkpoint["save_id"]
    assert receipt["revision"] == checkpoint["revision"] == views["manifest.json"]["revision"]
    assert views["active-session.json"] is None
    due = parse(fetch(state, PREFIX + "due.json", "learner_data", "locate due item"))
    entry, = (row for row in due if row["item"] == item and row["due"] <= "2026-12-03")
    assert entry["path"] == PREFIX + "lexical.jsonl"
    states = [parse(line) for line in fetch(state, entry["path"], "learner_data", "verify due locator").splitlines()]
    record, = (row for row in states if row["item"] == item)
    assert record["due"] == entry["due"] and (record["level"], record["stage"]) == (3, 0)
    fetch(source, "runtime/entry.md", "instruction", "reuse already pinned rules in this replay")
    return {"mode": "CLI exact-path replay", "authoritative_head": head, "branch": BRANCH,
            "intent": ["RESUME_SESSION", "REVIEW_DUE"], "as_of": "2026-12-03",
            "files": rows, "connector_calls": None, "github_api_calls": git.metrics["api_calls"],
            "duplicate_download_bytes": 0, "unrouted_files": 0, "scope_complete": True,
            "elapsed_ms": round((monotonic() - started) * 1000)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_commit")
    parser.add_argument("state_commit")
    args = parser.parse_args()
    if not sha(args.source_commit) or not sha(args.state_commit):
        parser.error("Pass full immutable Git commit SHAs.")
    print(canonical(audit(args.source_commit, args.state_commit)).decode())
