"""Measure exact GitHub-side retrieval for a completed synthetic fixture."""

import argparse
from math import ceil
from time import monotonic

from engine import BRANCH, OVERVIEW, PREFIX, GitHub, canonical, parse, sha


def audit(source, state, start_base=None):
    started = monotonic()
    git = GitHub()
    head = git.head()
    rows = []
    cache = {}

    def fetch(commit, path, category, reason, intent):
        key = commit, path
        repeated = key in cache
        if not repeated:
            raw = git.read(commit, path)
            cache[key] = raw
        raw = cache[key]
        rows.append({"commit": commit, "path": path, "category": category, "reason": reason,
                     "intent": intent,
                     "bytes": len(raw), "estimated_tokens": ceil(len(raw.decode()) / 4),
                     "cached": repeated})
        return raw

    resume_intent = "RESUME_SESSION+REVIEW_DUE"
    fetch(source, "runtime/entry.md", "instruction", "F00 operational rules", resume_intent)
    views = {
        name: parse(fetch(state, PREFIX + name, "learner_data", reason, resume_intent))
        for name, reason in (
            ("manifest.json", "verify result revision"),
            ("active-session.json", "verify session closure"),
            ("checkpoint.json", "identify the saved next step and receipt"),
        )
    }
    checkpoint = views["checkpoint.json"]
    item = checkpoint["item"]
    receipt = parse(fetch(state, checkpoint["receipt"], "evidence", "verify acknowledged save", resume_intent))
    assert receipt["session_id"] == checkpoint["session_id"]
    assert receipt["save_id"] == checkpoint["save_id"]
    assert receipt["revision"] == checkpoint["revision"] == views["manifest.json"]["revision"]
    assert views["active-session.json"] is None
    due = parse(fetch(state, PREFIX + "due.json", "learner_data", "locate due item", resume_intent))
    entry, = (row for row in due if row["item"] == item and row["due"] <= "2026-12-03")
    assert entry["path"] == PREFIX + "lexical.jsonl"
    raw = fetch(state, entry["path"], "learner_data", "verify due locator", resume_intent)
    states = [parse(line) for line in raw.splitlines()]
    record, = (row for row in states if row["item"] == item)
    assert record["due"] == entry["due"] and (record["level"], record["stage"]) == (3, 0)
    intents = [resume_intent]
    if start_base:
        start_intent = "START_LEARNING"
        intents.insert(0, start_intent)
        fetch(source, "runtime/entry.md", "instruction", "reuse pinned F00 operational rules", start_intent)
        overview = {
            name: parse(fetch(start_base, PREFIX + name, "learner_data", reason, start_intent))
            for name, reason in zip(OVERVIEW, (
                "identify installation and revision", "read the learner timezone",
                "check for an existing lock", "locate unfinished work", "read the progress overview",
            ), strict=True)
        }
        assert overview["active-session.json"] is None
        assert overview["manifest.json"]["store"] == receipt["store"]
        prompts = parse(fetch(source, "runtime/prompts.json", "content", "show exercise before assessment", start_intent))
        assert item in prompts
    return {"mode": "CLI exact-path replay", "authoritative_head": head, "branch": BRANCH,
            "intent": intents, "as_of": "2026-12-03",
            "files": rows, "connector_calls": None, "github_api_calls": git.metrics["api_calls"],
            "duplicate_download_bytes": 0, "unrouted_files": 0, "scope_complete": True,
            "elapsed_ms": round((monotonic() - started) * 1000)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_commit")
    parser.add_argument("state_commit")
    parser.add_argument("--start-base", help="Replay the pre-lock overview at this immutable commit.")
    args = parser.parse_args()
    if not all(sha(commit) for commit in (args.source_commit, args.state_commit, args.start_base)
               if commit is not None):
        parser.error("Pass full immutable Git commit SHAs.")
    print(canonical(audit(args.source_commit, args.state_commit, args.start_base)).decode())
