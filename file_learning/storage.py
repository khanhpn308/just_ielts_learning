"""Build and verify authoritative file publication candidates."""

import re
from collections import Counter
from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from file_learning.analytics import aggregate, current, fact, partition
from file_learning.indexes import Builder, Reader
from file_learning.ledger import replay
from file_learning.records import (
    canonical,
    digest,
    encode_jsonl,
    parse_jsonl,
    parse_object,
)
from file_learning.srs import POLICY, decay

MANIFEST = "progress/manifest.json"
PROFILE = "progress/profile.json"
ACTIVE = "progress/active-session.json"
CHECKPOINT = "progress/checkpoint.json"
OVERVIEW = "progress/analytics/overview.json"
SCHEMA = "file-learning-record-v1"
MAX_ISSUE = 60_000
MAX_FILE = 128 * 1024
MAX_OBSERVATIONS = 500


def require(condition, code):
    if not condition:
        raise ValueError(code)


def fields(value, names):
    require(isinstance(value, dict) and set(value) == set(names.split()), "INVALID_FIELDS")


def uuid_string(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}", value)


def record(repository, ref, path, *, optional=False):
    body = repository.read(ref, path, optional=optional)
    return parse_object(body, max_bytes=MAX_FILE) if body is not None else None


def receipt_path(save_id):
    require(uuid_string(save_id), "INVALID_SAVE_ID")
    return f"progress/receipts/{save_id[:2]}/{save_id}.json"


def init_files(installation_id, timezone, *, maintenance=False, target=7.5):
    require(uuid_string(installation_id), "INVALID_INSTALLATION_ID")
    UUID(installation_id)
    ZoneInfo(timezone)
    require(type(maintenance) is bool and 0 < target <= 9, "INVALID_PROFILE")
    manifest = {
        "installation_id": installation_id, "schema_version": SCHEMA,
        "policy_version": POLICY["version"], "revision": 0, "sequence": 0,
        "indexes": Builder().build({}), "maintenance_through": None,
        "last_save": None, "coverage": "complete",
    }
    return {path: canonical(value) for path, value in {
        MANIFEST: manifest,
        PROFILE: {"installation_id": installation_id, "timezone": timezone,
                  "band_target": target, "maintenance_authorized": maintenance},
        ACTIVE: {"session": None}, CHECKPOINT: {"checkpoint": None},
        OVERVIEW: {"history": aggregate({}, include_scores=False), "current": None},
    }.items()}


def checked_manifest(store, head, installation_id):
    manifest = record(store, head, MANIFEST)
    fields(manifest, "installation_id schema_version policy_version revision sequence indexes maintenance_through last_save coverage")
    require(manifest["installation_id"] == installation_id
            and manifest["schema_version"] == SCHEMA and manifest["policy_version"] == POLICY["version"]
            and type(manifest["revision"]) is int and manifest["revision"] >= 0
            and type(manifest["sequence"]) is int and manifest["sequence"] >= 0,
            "INVALID_INSTALLATION_STATE")
    return manifest


def authorize(request, installation_id):
    fields(request, "operation payload approved_digest")
    payload = request["payload"]
    common = "installation_id session_id"
    operation = request["operation"]
    options = {
        "start": f"{common} base_revision purpose",
        "save": f"{common} base_revision lock_generation save_id observations checkpoint",
        "close_empty": f"{common} base_revision lock_generation save_id",
        "due": "installation_id as_of topic include_early override_defer limit cursor commit",
        "sync": "installation_id upstream_commit content_head",
        "sync_preview": "installation_id",
    }
    require(operation in options, "UNSUPPORTED_OPERATION")
    fields(payload, options[operation])
    require(payload["installation_id"] == installation_id, "INSTALLATION_SCOPE")
    require(request["approved_digest"] == digest(payload), "APPROVAL_MISMATCH")
    if operation in ("start", "save", "close_empty"):
        require(uuid_string(payload["session_id"])
                and type(payload["base_revision"]) is int and payload["base_revision"] >= 0,
                "INVALID_SESSION_REQUEST")
    return operation, payload


def _ledger(store, head):
    all_records, history = [], []
    for path in store.paths(head, "progress/observations/"):
        raw = store.read(head, path)
        for line, observation in enumerate(parse_jsonl(raw, max_bytes=MAX_FILE, max_records=MAX_OBSERVATIONS)):
            history.append((observation, {"path": path, "line": line}))
            all_records.append(observation)
    require([row["sequence"] for row in all_records] == list(range(1, len(all_records) + 1)),
            "LEDGER_SEQUENCE_INTEGRITY")
    return all_records, history


def _receipt_index(store, head):
    return [record(store, head, path) | {"path": path}
            for path in store.paths(head, "progress/receipts/")]


def _derived(files, manifest, states, history, receipts, observations, as_of):
    builder = Builder()
    manifest["indexes"] = builder.build(states, history, receipts)
    files.update(builder.files)
    overview = {
        "revision": manifest["revision"], "current": current(
            states, as_of=as_of, maintenance_coverage=manifest["maintenance_through"],
            coverage=manifest["coverage"],
        ),
        "history": aggregate(partition(observations), coverage=manifest["coverage"], include_scores=False),
    }
    files[OVERVIEW] = canonical(overview)


def _replay(rows, installation_id):
    facts = []
    # Sequence is publication metadata. The frozen evidence validator accepts only its input envelope.
    clean = [{key: value for key, value in row.items() if key != "sequence"} for row in rows]
    states, _, _ = replay(clean, installation_id, observe=lambda row, old, new: facts.append(fact(row, old, new)))
    return states, facts


def _start(store, head, manifest, active, payload, now):
    if active is not None:
        return {"status": "RESUME_ACTIVE", "session": active, "commit": head}
    require(payload["base_revision"] == manifest["revision"], "STALE_REVISION")
    purpose = payload["purpose"]
    require(isinstance(purpose, str) and 1 <= len(purpose.strip()) <= 200, "INVALID_PURPOSE")
    manifest["revision"] += 1
    lock = {
        "session_id": payload["session_id"], "generation": manifest["revision"],
        "installation_id": payload["installation_id"], "opened_at": now.isoformat(),
        "purpose": purpose, "status": "active",
    }
    files = {MANIFEST: canonical(manifest), ACTIVE: canonical({"session": lock})}
    published = store.publish(head, files, "Open tracked IELTS session")
    require(record(store, published, ACTIVE) == {"session": lock}
            and record(store, published, MANIFEST) == manifest, "PUBLICATION_UNCERTAIN")
    return {"status": "LOCKED", "commit": published, "session": lock}


def _verify_receipt(store, head, path, receipt):
    revision = receipt["revision"]
    published = store.receipt_commit(head, path)
    require(record(store, published, path) == receipt
            and record(store, published, MANIFEST)["revision"] == revision
            and record(store, published, ACTIVE)["session"] is None, "PUBLICATION_UNCERTAIN")
    if receipt["kind"] == "save":
        checkpoint = record(store, published, CHECKPOINT)["checkpoint"]
        require(checkpoint["save_id"] == receipt["save_id"]
                and checkpoint["session_id"] == receipt["session_id"]
                and digest(checkpoint["next_action"]) == receipt["checkpoint_digest"],
                "PUBLICATION_UNCERTAIN")
    return {"status": "SAVED" if receipt["kind"] == "save" else "CLOSED_EMPTY",
            "commit": published, "receipt": receipt}


def _order_rows(store, payload, active, profile, now):
    rows = payload["observations"]
    require(isinstance(rows, list) and 1 <= len(rows) <= MAX_OBSERVATIONS, "EMPTY_OR_OVERSIZED_SAVE")
    require(any(row["kind"] not in ("session", "encounter", "verification")
                or row["kind"] == "encounter" and row["payload"]["mode"] in ("encounter", "guided")
                for row in rows), "EMPTY_LEARNING_SAVE")
    opened = datetime.fromisoformat(active["opened_at"])
    for row in rows:
        require(row["session_id"] == payload["session_id"], "OBSERVATION_SESSION_MISMATCH")
        observed = datetime.fromisoformat(row["observed_at"])
        require(opened <= observed <= now and row["timezone"] == profile["timezone"],
                "OBSERVATION_CLOCK_SCOPE")
        for source in row["source_refs"] + ([row["payload"]["rubric_ref"]]
                                           if row["payload"].get("rubric_ref") else []):
            store.verify_source(source)
    return sorted(rows, key=lambda row: datetime.fromisoformat(row["observed_at"]))


def _add_history(files, history, prior, rows, sequence):
    assigned = [{**row, "sequence": seq} for seq, row in enumerate(rows, start=sequence + 1)]
    for index in range(0, len(assigned), 100):
        batch = assigned[index:index + 100]
        path = f'progress/observations/{batch[0]["sequence"]:012d}.jsonl'
        encoded = encode_jsonl(batch)
        require(len(encoded) <= MAX_FILE, "LEDGER_PAGE_TOO_LARGE")
        files[path] = encoded
        history.extend((row, {"path": path, "line": line}) for line, row in enumerate(batch))
    return prior + assigned


def _save(store, head, manifest, active, profile, payload, request, now, *, empty=False):
    path = receipt_path(payload["save_id"])
    if existing := record(store, head, path, optional=True):
        require(existing["approved_digest"] == request["approved_digest"]
                and existing["kind"] == request["operation"], "RECEIPT_CONFLICT")
        return _verify_receipt(store, head, path, existing)
    require(active is not None and active["session_id"] == payload["session_id"]
            and active["generation"] == payload["lock_generation"], "ACTIVE_SESSION_REQUIRED")
    require(payload["base_revision"] == manifest["revision"], "STALE_REVISION")
    rows = [] if empty else _order_rows(store, payload, active, profile, now)
    files = {ACTIVE: canonical({"session": None})}
    manifest["revision"] += 1
    receipt = {
        "kind": request["operation"], "installation_id": manifest["installation_id"],
        "session_id": payload["session_id"], "save_id": payload["save_id"],
        "approved_digest": request["approved_digest"], "revision": manifest["revision"],
        "sequence": manifest["sequence"] + len(rows),
        "observations": [row["observation_id"] for row in rows],
        "counts": dict(Counter(row["kind"] for row in rows)),
        "schema_version": SCHEMA, "policy_version": POLICY["version"],
    }
    if not empty:
        checkpoint = payload["checkpoint"]
        require(isinstance(checkpoint, str) and 1 <= len(checkpoint.strip()) <= 1000, "INVALID_CHECKPOINT")
        manifest["last_save"] = payload["save_id"]
        files[CHECKPOINT] = canonical({"checkpoint": {
            "session_id": payload["session_id"], "save_id": payload["save_id"], "next_action": checkpoint,
        }})
        receipt["checkpoint_digest"] = digest(checkpoint)
        prior, history = _ledger(store, head)
        require(len(prior) == manifest["sequence"], "LEDGER_COUNT_INTEGRITY")
        receipts = [*_receipt_index(store, head), receipt | {"path": path}]
        combined = _add_history(files, history, prior, rows, manifest["sequence"])
        manifest["sequence"] = len(combined)
        states, facts = _replay(combined, manifest["installation_id"])
        _derived(files, manifest, states, history, receipts, facts,
                 now.astimezone(ZoneInfo(profile["timezone"])).date().isoformat())
    files[MANIFEST] = canonical(manifest)
    files[path] = canonical(receipt)
    return _verify_receipt(store, store.publish(head, files, "Publish verified IELTS session"), path, receipt)


def process(store, request, installation_id, now):
    operation, payload = authorize(request, installation_id)
    head = store.head()
    if operation in ("sync", "sync_preview"):
        return store.sync(operation, payload, installation_id)
    if operation == "due" and payload["commit"] is not None:
        head = store.pinned_state(payload["commit"])
    manifest = checked_manifest(store, head, installation_id)
    if operation == "due":
        indexes = Reader(store.read_at_path, commit=head, directories=manifest["indexes"])
        result = indexes.ranked(payload["as_of"], topic=payload["topic"], include_early=payload["include_early"],
                                override_defer=payload["override_defer"], limit=payload["limit"], cursor=payload["cursor"])
        return {"status": "READ_ONLY", "results": result,
                "maintenance_through": manifest["maintenance_through"]}
    active = record(store, head, ACTIVE)["session"]
    if operation == "start":
        return _start(store, head, manifest, active, payload, now)
    profile = record(store, head, PROFILE)
    return _save(store, head, manifest, active, profile, payload, request, now, empty=operation == "close_empty")


def maintain(store, installation_id, now):
    head = store.head()
    manifest = checked_manifest(store, head, installation_id)
    profile = record(store, head, PROFILE)
    require(profile["maintenance_authorized"] is True, "MAINTENANCE_NOT_AUTHORIZED")
    local = now.astimezone(ZoneInfo(profile["timezone"]))
    as_of = local.date().isoformat()
    if local.strftime("%H:%M") < POLICY["maintenance_local_time"]:
        return {"status": "BEFORE_SCHEDULE", "commit": head}
    indexes = Reader(store.read_at_path, commit=head, directories=manifest["indexes"])
    candidate_refs = indexes.select("by_decay_date", upper=[as_of, chr(0x10FFFF)])
    rows = []
    for (_, domain, kid), candidate in candidate_refs:
        state = indexes.exact(domain, kid)
        require(state["cycle"]["id"] == candidate["cycle"]
                and state["cycle"]["applied"] + 1 == candidate["ordinal"], "DECAY_INDEX_MISMATCH")
        _, events = decay(state, as_of=as_of, installation_id=installation_id)
        rows.extend({**event, "recorded_at": now.isoformat(), "schema_version": SCHEMA} for event in events)
        if len(rows) >= 100:
            break
    if not rows:
        return {"status": "NO_CHANGES", "commit": head, "as_of": as_of}
    prior, history = _ledger(store, head)
    receipts = _receipt_index(store, head)
    files = {}
    combined = _add_history(files, history, prior, rows, manifest["sequence"])
    states, facts = _replay(combined, installation_id)
    manifest["sequence"] = len(combined)
    manifest["revision"] += 1
    if len(rows) < 100:
        manifest["maintenance_through"] = as_of
    _derived(files, manifest, states, history, receipts, facts, as_of)
    files[MANIFEST] = canonical(manifest)
    published = store.publish(head, files, "Apply IELTS mastery decay")
    require(record(store, published, MANIFEST) == manifest, "PUBLICATION_UNCERTAIN")
    return {"status": "MAINTAINED", "count": len(rows), "commit": published}
