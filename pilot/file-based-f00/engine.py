"""Synthetic first-assessment pilot. Run the workflow only in the fixture repository."""

import base64
import json
import re
import subprocess
import sys
from datetime import date, timedelta
from hashlib import sha256
from time import monotonic
from uuid import UUID

REPOSITORY = "khanhpn308/ielts-file-f00-synthetic"
REPOSITORY_ID = 1480709029
STORE = "f00-synthetic-1480709029"
BRANCH = "f00-state"
POLICY = "file-learning-policy-v1"
SCHEMA = "f00-synthetic-v1"
DAY = date(2026, 12, 2)
ITEMS = {"allocate", "coherent"}
PREFIX = "fixture/"
OVERVIEW = ("manifest.json", "profile.json", "active-session.json", "checkpoint.json", "overview.json")


class Rejected(Exception):
    pass


def require(condition, code):
    if not condition:
        raise Rejected(code)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":"), sort_keys=True).encode()


def digest(value):
    return sha256(canonical(value)).hexdigest()


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "DUPLICATE_KEYS")
    return result


def reject_number(_):
    raise Rejected("INVALID_NUMBER")


def parse(raw):
    require(len(raw) <= 16_384, "SIZE_LIMIT")
    try:
        return json.loads(raw, object_pairs_hook=unique, parse_constant=reject_number)
    except (ValueError, RecursionError) as exc:
        raise Rejected("INVALID_JSON") from exc


def fields(value, keys):
    require(isinstance(value, dict) and value.keys() == set(keys.split()), "INVALID_FIELDS")


def sha(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value) is not None


def stable_id(value):
    try:
        require(str(UUID(value)) == value, "INVALID_ID")
    except (ValueError, TypeError, AttributeError) as exc:
        raise Rejected("INVALID_ID") from exc


def documents(values):
    return {PREFIX + path: canonical(value) + b"\n" for path, value in values.items()}


def projection(observations):
    require(len(observations) <= len(ITEMS), "FIXTURE_CAPACITY")
    states, due = [], []
    for entry in observations:
        fields(entry, "session_id save_id observation_id item answer outcome schema policy kind local_date "
                      "observed_at timezone utc_offset_seconds source")
        for key in ("session_id", "save_id", "observation_id"):
            stable_id(entry[key])
        fields(entry["source"], "repo commit path id")
        require(entry["item"] in ITEMS and entry["outcome"] == "productive"
                and entry["local_date"] == DAY.isoformat() and entry["policy"] == POLICY
                and entry["schema"] == SCHEMA and entry["kind"] == "synthetic_lexical_assessment"
                and entry["observed_at"] == "2026-12-02T08:00:00Z"
                and entry["timezone"] == "Asia/Bangkok" and entry["utc_offset_seconds"] == 25200
                and entry["source"] == {"repo": REPOSITORY, "commit": entry["source"]["commit"],
                                        "path": "runtime/material.json", "id": entry["item"]}
                and sha(entry["source"]["commit"]), "INVALID_HISTORY")
        review_date = (date.fromisoformat(entry["local_date"]) + timedelta(days=1)).isoformat()
        row = {"item": entry["item"], "level": 3, "stage": 0, "due": review_date}
        states.append(row)
        due.append({"item": entry["item"], "due": review_date, "path": PREFIX + "lexical.jsonl"})
    for key in ("item", "observation_id", "session_id", "save_id"):
        require(len({row[key] for row in observations}) == len(observations), "DUPLICATE_HISTORY")
    return documents({
        "due.json": sorted(due, key=lambda row: (row["due"], row["item"])),
        "overview.json": {"assessed": len(observations), "target": 2, "synthetic": True},
    }) | {
        PREFIX + "lexical.jsonl": b"".join(canonical(row) + b"\n" for row in states),
        PREFIX + "history.jsonl": b"".join(canonical(row) + b"\n" for row in observations),
    }


def initial():
    return documents({
        "manifest.json": {"store": STORE, "revision": 0, "policy": POLICY, "schema": SCHEMA},
        "profile.json": {"store": STORE, "synthetic": True, "timezone": "Asia/Bangkok"},
        "active-session.json": None,
        "checkpoint.json": None,
    }) | projection([])


def request_from_event(name, event, ref, actor):
    repo = event["repository"]
    require((repo["id"], repo["full_name"], repo["private"], repo["fork"])
            == (REPOSITORY_ID, REPOSITORY, True, False), "REPOSITORY_DENIED")
    require(ref == "refs/heads/main" and actor == repo["owner"]["login"]
            and event["sender"]["id"] == repo["owner"]["id"], "ACTOR_DENIED")
    if name == "workflow_dispatch":
        return parse(event["inputs"]["request"])
    require(name == "issues" and event["action"] == "opened", "EVENT_DENIED")
    issue = event["issue"]
    require(issue["user"]["id"] == event["sender"]["id"] and "pull_request" not in issue
            and issue["title"] == "IELTS synthetic F00 request", "ISSUE_DENIED")
    return parse(issue["body"])


def process(store, request, source_commit):
    require(isinstance(request, dict), "INVALID_REQUEST")
    operation = request.get("operation")
    if operation == "start":
        fields(request, "operation store base_commit session_id")
    else:
        require(operation == "save", "OPERATION_DENIED")
        fields(request, "operation payload approved_digest")
        fields(request["payload"], "store base_commit session_id save_id observation_id item answer outcome")
    payload = request if operation == "start" else request["payload"]
    require(payload["store"] == STORE and sha(payload["base_commit"]) and sha(source_commit), "SCOPE_DENIED")
    stable_id(payload["session_id"])
    head = store.head()
    snapshot = {key: parse(store.read(head, PREFIX + key)) for key in OVERVIEW}
    manifest = snapshot["manifest.json"]
    fields(manifest, "store revision policy schema")
    revision = manifest["revision"]
    require(manifest == {"store": STORE, "revision": revision, "policy": POLICY, "schema": SCHEMA}
            and type(revision) is int and 0 <= revision < 99, "INVALID_MANIFEST")
    require(snapshot["profile.json"] == parse(initial()[PREFIX + "profile.json"]), "INVALID_PROFILE")
    active = snapshot["active-session.json"]
    if active is not None:
        fields(active, "session_id revision")
        stable_id(active["session_id"])
        require(active["revision"] == revision, "INVALID_LOCK")

    if operation == "start":
        if active and active["session_id"] == payload["session_id"]:
            return {"status": "ACTIVE", "commit": head, "revision": revision}
        require(active is None, "ACTIVE_SESSION")
        require(head == payload["base_commit"], "STALE_HEAD")
        checkpoint = snapshot["checkpoint.json"]
        require(checkpoint is None or checkpoint["session_id"] != payload["session_id"], "CLOSED_SESSION")
        changed = documents({"manifest.json": manifest | {"revision": revision + 1},
                             "active-session.json": {"session_id": payload["session_id"], "revision": revision + 1}})
        commit = store.publish(head, changed, "Open synthetic F00 session")
        require(store.head() == commit and all(store.read(commit, p) == b for p, b in changed.items()),
                "LOCK_READBACK_UNCERTAIN")
        return {"status": "ACTIVE", "commit": commit, "revision": revision + 1}

    for key in ("save_id", "observation_id"):
        stable_id(payload[key])
    approved = digest(payload)
    require(request["approved_digest"] == approved, "APPROVAL_MISMATCH")
    receipt_path = PREFIX + "receipts/" + payload["save_id"] + ".json"
    prior = store.read(head, receipt_path, optional=True)
    if prior is not None:
        receipt = parse(prior)
        check_receipt(receipt, payload, receipt["revision"])
        commit = store.receipt_commit(head, receipt_path)
        require(store.read(commit, receipt_path) == prior
                and parse(store.read(commit, PREFIX + "checkpoint.json")) == checkpoint_for(payload, receipt),
                "RECEIPT_READBACK_UNCERTAIN")
        return {"status": "SAVED", "commit": commit, "receipt": receipt}

    require(head == payload["base_commit"], "STALE_HEAD")
    require(active == {"session_id": payload["session_id"], "revision": revision}, "LOCK_MISMATCH")
    material = parse(store.read(source_commit, "runtime/material.json"))
    require(isinstance(payload["item"], str) and payload["item"] in ITEMS and payload["outcome"] == "productive"
            and payload["answer"] == material[payload["item"]]["answer"], "EVIDENCE_DENIED")
    history = store.read(head, PREFIX + "history.jsonl")
    observations = [parse(row) for row in history.splitlines()]
    previous = projection(observations)
    require(all(store.read(head, path) == body for path, body in previous.items()
                if path != PREFIX + "overview.json")
            and snapshot["overview.json"] == parse(previous[PREFIX + "overview.json"]),
            "PROJECTION_DRIFT")
    observation = {key: payload[key] for key in ("session_id", "save_id", "observation_id", "item", "answer", "outcome")}
    observation |= {"schema": SCHEMA, "policy": POLICY, "kind": "synthetic_lexical_assessment",
                    "local_date": DAY.isoformat(), "observed_at": "2026-12-02T08:00:00Z",
                    "timezone": "Asia/Bangkok", "utc_offset_seconds": 25200,
                    "source": {"repo": REPOSITORY, "commit": source_commit, "path": "runtime/material.json",
                               "id": payload["item"]}}
    receipt = {"store": STORE, "policy": POLICY, "schema": SCHEMA, "session_id": payload["session_id"],
               "save_id": payload["save_id"], "approved_digest": approved,
               "observation_ids": [payload["observation_id"]], "count": 1, "revision": revision + 1}
    check_receipt(receipt, payload, revision + 1)
    changed = projection([*observations, observation]) | documents({
        "manifest.json": manifest | {"revision": revision + 1},
        "checkpoint.json": checkpoint_for(payload, receipt), "active-session.json": None,
    }) | {receipt_path: canonical(receipt) + b"\n"}
    commit = store.publish(head, changed, "Publish approved synthetic F00 assessment")
    verify_save(store, commit, receipt_path, changed)
    return {"status": "SAVED", "commit": commit, "receipt": receipt}



def checkpoint_for(payload, receipt):
    return {"session_id": payload["session_id"], "save_id": payload["save_id"],
            "receipt": PREFIX + "receipts/" + payload["save_id"] + ".json",
            "revision": receipt["revision"], "next": "review_due", "item": payload["item"]}

def check_receipt(receipt, payload, revision):
    require(receipt == {
        "store": STORE, "policy": POLICY, "schema": SCHEMA, "session_id": payload["session_id"],
        "save_id": payload["save_id"], "approved_digest": digest(payload),
        "observation_ids": [payload["observation_id"]], "count": 1, "revision": revision,
    }, "RECEIPT_CONFLICT")


def verify_save(store, commit, receipt_path, changed):
    require(all(store.read(commit, p) == b for p, b in changed.items())
            and store.read(store.head(), receipt_path) == changed[receipt_path], "RECEIPT_READBACK_UNCERTAIN")


def stale_ref(response):
    try:
        errors = json.loads(response).get("errors", [])
    except (ValueError, AttributeError):
        return False
    return any(
        error.get("path") == ["createCommitOnBranch"] and (
            error.get("type") == "STALE_DATA"
            or re.fullmatch(r"is at [0-9a-f]{40} but expected [0-9a-f]{40}", error.get("message", ""))
        )
        for error in errors
    )


class GitHub:
    def __init__(self):
        self.metrics = {"api_calls": 0, "file_reads": 0, "source_bytes": 0, "state_bytes": 0}
        repo = parse(self.api(f"repos/{REPOSITORY}"))
        require((repo["id"], repo["private"], repo["fork"]) == (REPOSITORY_ID, True, False),
                "REPOSITORY_DENIED")

    def api(self, path, *args, stdin=None, optional=False):
        self.metrics["api_calls"] += 1
        command = ["gh", "api", path, *args]
        try:
            response = subprocess.run(command, input=stdin, capture_output=True, timeout=35, check=False)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise Rejected("GITHUB_UNCERTAIN") from exc
        if response.returncode:
            if optional and b"(HTTP 404)" in response.stderr:
                return None
            raise Rejected("STALE_HEAD" if path == "graphql" and stale_ref(response.stdout)
                           else "GITHUB_UNCERTAIN")
        return response.stdout

    def branch(self):
        return parse(self.api(f"repos/{REPOSITORY}/git/ref/heads/{BRANCH}"))

    def head(self):
        return self.branch()["object"]["sha"]

    def read(self, commit, path, optional=False):
        require(sha(commit), "INVALID_COMMIT")
        body = self.api(f"repos/{REPOSITORY}/contents/{path}?ref={commit}",
                        "-H", "Accept: application/vnd.github.raw+json", optional=optional)
        self.metrics["file_reads"] += 1
        self.metrics["state_bytes" if path.startswith(PREFIX) else "source_bytes"] += len(body or b"")
        return body

    def receipt_commit(self, head, path):
        raw = self.api(f"repos/{REPOSITORY}/commits?sha={head}&path={path}&per_page=1")
        commits = json.loads(raw)
        require(len(commits) == 1, "RECEIPT_READBACK_UNCERTAIN")
        return commits[0]["sha"]

    def publish(self, expected_head, changed, title):
        branch = self.branch()
        require(branch["object"]["sha"] == expected_head, "STALE_HEAD")
        query = "mutation($input:CreateCommitOnBranchInput!){createCommitOnBranch(input:$input){commit{oid}}}"
        args = {"branch": {"id": branch["node_id"]},
                "expectedHeadOid": expected_head, "message": {"headline": title},
                "fileChanges": {"additions": [{"path": p, "contents": base64.b64encode(b).decode()}
                                               for p, b in sorted(changed.items())]}}
        raw = self.api("graphql", "--input", "-", stdin=canonical({"query": query, "variables": {"input": args}}))
        commit = parse(raw)["data"]["createCommitOnBranch"]["commit"]["oid"]
        require(sha(commit), "GITHUB_UNCERTAIN")
        return commit


def main():
    started = monotonic()
    import os
    from pathlib import Path

    try:
        # GitHub supplies this bounded event envelope. The separately parsed request has a stricter limit.
        with Path(os.environ["GITHUB_EVENT_PATH"]).open("rb") as event_file:
            event = json.load(event_file)
        request = request_from_event(os.environ["GITHUB_EVENT_NAME"], event,
                                     os.environ["GITHUB_REF"], os.environ["GITHUB_ACTOR"])
        store = GitHub()
        result = process(store, request, os.environ["GITHUB_SHA"])
    except Rejected as exc:
        print(canonical({"status": "PENDING" if str(exc).endswith("UNCERTAIN") else "NOT_SAVED",
                         "code": str(exc)}).decode())
        return 1
    except (TypeError, KeyError, ValueError, IndexError):
        print('{"status":"PENDING","code":"INVALID_PROVIDER_OR_STATE"}')
        return 1
    print(canonical(result).decode())
    print(canonical({"worker_metrics": store.metrics | {
        "elapsed_ms": round((monotonic() - started) * 1000)
    }}).decode())
    return 0


if __name__ == "__main__":
    sys.exit(main())
