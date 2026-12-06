"""Build and verify authoritative file publication candidates."""

import re
from collections import Counter, defaultdict
from datetime import date, datetime
from hashlib import sha256
from uuid import UUID
from zoneinfo import ZoneInfo

from file_learning.assessment import validate_new_practice
from file_learning.analytics import (
    aggregate,
    current,
    fact,
    merge_save,
    partition,
    period_bounds,
)
from file_learning.indexes import (
    FAMILIES,
    Builder,
    Reader,
    encode_cursor,
    history_entries,
    read_cursor,
    state_bucket,
    state_entries,
    state_index_key,
)
from file_learning.ledger import apply_event, identity, replay
from file_learning.records import (
    STATE_DOCUMENTS,
    canonical,
    digest,
    encode_jsonl,
    parse_jsonl,
    parse_object,
    validate_observation,
    validate_save_shape,
)
from file_learning.srs import POLICY, decay

MANIFEST = "progress/manifest.json"
PROFILE = "progress/profile.json"
ACTIVE = "progress/active-session.json"
CHECKPOINT = "progress/checkpoint.json"
OVERVIEW = "progress/analytics/overview.json"
SCHEMA = "file-learning-record-v1"
PROJECTIONS = "progress/projection-format.json"
MAX_ISSUE = 60_000
MAX_FILE = 128 * 1024
MAX_OBSERVATIONS = 500
DECAY_ITEMS_PER_BATCH = 12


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
    require(STATE_DOCUMENTS["manifest"].is_valid(manifest)
            and manifest["installation_id"] == installation_id and set(manifest["indexes"]) == set(FAMILIES),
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
        "errors": "installation_id group_id limit commit cursor" if "cursor" in payload
                  else "installation_id group_id limit commit",
        "report": ("installation_id as_of period start end skill topic knowledge_kind commit score_limit score_cursor"
                   if "score_limit" in payload or "score_cursor" in payload
                   else "installation_id as_of period start end skill topic knowledge_kind commit"),
        "sync": "installation_id upstream_commit content_head",
        "sync_preview": "installation_id",
        "set_workload_default": "installation_id base_revision default_session_minutes",
    }
    require(isinstance(operation, str) and operation in options, "UNSUPPORTED_OPERATION")
    fields(payload, options[operation])
    require(payload["installation_id"] == installation_id, "INSTALLATION_SCOPE")
    require(request["approved_digest"] == digest(payload), "APPROVAL_MISMATCH")
    if operation in ("start", "save", "close_empty"):
        require(uuid_string(payload["session_id"])
                and type(payload["base_revision"]) is int and payload["base_revision"] >= 0,
                "INVALID_SESSION_REQUEST")
    if operation in ("due", "errors"):
        require(type(payload["limit"]) is int and 1 <= payload["limit"] <= 100, "INVALID_PAGE_SIZE")
    if operation == "due":
        require(type(payload["include_early"]) is bool and type(payload["override_defer"]) is bool,
                "INVALID_DUE_FILTER")
    if operation in ("due", "report"):
        require(date.fromisoformat(payload["as_of"]).isoformat() == payload["as_of"], "INVALID_AS_OF")
        require(payload["topic"] is None or (
            isinstance(payload["topic"], str) and re.fullmatch(r"[a-z0-9_]+", payload["topic"])
        ), "INVALID_TOPIC")
    if operation == "report" and "score_limit" in payload:
        require(type(payload["score_limit"]) is int and 1 <= payload["score_limit"] <= 20,
                "INVALID_PAGE_SIZE")
        require(payload["score_cursor"] is None or payload["commit"] is not None, "SCORE_CURSOR_REQUIRES_COMMIT")
    if operation == "errors":
        require(payload["group_id"] is None or uuid_string(payload["group_id"]), "INVALID_ERROR_GROUP")
    if operation == "set_workload_default":
        require(type(payload["base_revision"]) is int and payload["base_revision"] >= 0,
                "INVALID_WORKLOAD_REQUEST")
        mins = payload["default_session_minutes"]
        require(mins is None or (type(mins) is int and 1 <= mins <= 480), "INVALID_WORKLOAD_DEFAULT")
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
    files[PROJECTIONS] = canonical({"version": 0 if any(
        row["kind"] == "verification" for row in observations
    ) else 2})
    for (domain, kid), state in states.items():
        for day, evidence in state["days"].items():
            files[review_day_path(day, domain, kid)] = canonical(evidence)


def review_day_path(day, domain, kid):
    require(domain in ("lexical", "grammar", "error")
            and date.fromisoformat(day).isoformat() == day, "INVALID_REVIEW_DAY_LOCATOR")
    key = sha256(kid.encode()).hexdigest()
    return f"progress/review-days/{day}/{domain}/{key}.json"


def _replay(rows, installation_id):
    facts = []
    # Sequence is publication metadata. The frozen evidence validator accepts only its input envelope.
    clean = [{key: value for key, value in row.items() if key != "sequence"} for row in rows]
    states, _, _ = replay(clean, installation_id, observe=lambda row, old, new: facts.append(fact(row, old, new)))
    return states, facts


def _set_workload_default(store, head, manifest, profile, payload):
    require(payload["base_revision"] == manifest["revision"], "STALE_REVISION")
    updated = {**profile, "default_session_minutes": payload["default_session_minutes"]}
    require(STATE_DOCUMENTS["profile"].is_valid(updated), "INVALID_PROFILE")
    manifest["revision"] += 1
    files = {MANIFEST: canonical(manifest), PROFILE: canonical(updated)}
    published = store.publish(head, files, "Update IELTS default session workload")
    require(record(store, published, PROFILE) == updated
            and record(store, published, MANIFEST) == manifest, "PUBLICATION_UNCERTAIN")
    return {"status": "PROFILE_UPDATED", "commit": published, "revision": manifest["revision"],
            "default_session_minutes": updated["default_session_minutes"]}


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
    lock_path = f'progress/session-locks/{lock["session_id"]}.json'
    require(record(store, head, lock_path, optional=True) is None, "SESSION_ID_REUSE")
    files = {MANIFEST: canonical(manifest), ACTIVE: canonical({"session": lock}), lock_path: canonical(lock)}
    published = store.publish(head, files, "Open tracked IELTS session")
    require(record(store, published, ACTIVE) == {"session": lock}
            and record(store, published, MANIFEST) == manifest, "PUBLICATION_UNCERTAIN")
    return {"status": "LOCKED", "commit": published, "session": lock}


def _verify_receipt(store, path, receipt, request, *, expected_commit=None):
    """Bind exact approved evidence to the single original publication.

    Ledger pages are addressed by the parent's sequence, not a global scan
    or an untrusted receipt/index locator. At most five pages for one save.
    """
    payload = request["payload"]
    require(STATE_DOCUMENTS["receipt"].is_valid(receipt), "INVALID_SAVE_RECEIPT")
    require(path == receipt_path(payload["save_id"])
            and receipt["kind"] == request["operation"]
            and receipt["approved_digest"] == request["approved_digest"]
            and all(receipt[k] == payload[k] for k in ("installation_id", "session_id", "save_id")),
            "RECEIPT_CONFLICT")
    empty = request["operation"] == "close_empty"
    if not empty:
        validate_save_shape(payload)
    rows = [] if empty else sorted(payload["observations"],
                                    key=lambda row: datetime.fromisoformat(row["observed_at"]))
    ids = [row["observation_id"] for row in rows]
    require(len(ids) == len(set(ids)) and receipt["observations"] == ids
            and receipt["counts"] == dict(Counter(row["kind"] for row in rows)),
            "RECEIPT_EVIDENCE_MISMATCH")
    if not empty:
        require(receipt["checkpoint_digest"] == digest(payload["checkpoint"]),
                "RECEIPT_EVIDENCE_MISMATCH")
    authoritative = store.head()
    require(record(store, authoritative, path, optional=True) == receipt, "PUBLICATION_UNCERTAIN")
    published = store.receipt_commit(authoritative, path)
    require(expected_commit is None or published == expected_commit, "PUBLICATION_UNCERTAIN")
    parent = store.publication_parent(published)
    require(record(store, parent, path, optional=True) is None
            and record(store, published, path) == receipt, "PUBLICATION_UNCERTAIN")
    before = checked_manifest(store, parent, payload["installation_id"])
    after = checked_manifest(store, published, payload["installation_id"])
    latest = checked_manifest(store, authoritative, payload["installation_id"])
    lock = record(store, parent, ACTIVE)["session"]
    require(lock is not None and lock["installation_id"] == payload["installation_id"]
            and lock["session_id"] == payload["session_id"]
            and lock["generation"] == payload["lock_generation"]
            and lock["generation"] <= payload["base_revision"] <= before["revision"]
            and receipt["base_revision"] == before["revision"]
            and receipt["revision"] == before["revision"] + 1 == after["revision"]
            and receipt["sequence"] == before["sequence"] + len(rows) == after["sequence"]
            and latest["revision"] >= after["revision"] and latest["sequence"] >= after["sequence"]
            and record(store, published, ACTIVE)["session"] is None,
            "PUBLICATION_UNCERTAIN")
    if not empty:
        checkpoint = {"checkpoint": {"save_id": payload["save_id"], "session_id": payload["session_id"],
                                     "next_action": payload["checkpoint"]}}
        require(record(store, published, CHECKPOINT) == checkpoint
                and after["last_save"] == payload["save_id"], "PUBLICATION_UNCERTAIN")
    else:
        require(record(store, published, CHECKPOINT) == record(store, parent, CHECKPOINT)
                and after["last_save"] == before["last_save"], "PUBLICATION_UNCERTAIN")
    for offset in range(0, len(rows), 100):
        start = before["sequence"] + offset + 1
        page = f"progress/observations/{start:012d}.jsonl"
        expected = encode_jsonl([{**row, "sequence": seq}
                                for seq, row in enumerate(rows[offset:offset + 100], start=start)])
        require(store.read(parent, page, optional=True) is None, "PUBLICATION_UNCERTAIN")
        actual = store.read(published, page)
        require(actual == expected, "RECEIPT_LEDGER_MISMATCH")
        if authoritative != published:
            require(store.read(authoritative, page) == actual, "RECEIPT_LEDGER_MISMATCH")
    return {"status": "CLOSED_EMPTY" if empty else "SAVED",
            "commit": published, "receipt": receipt}


def _order_rows(store, head, payload, active, profile, now):
    rows = payload["observations"]
    require(isinstance(rows, list) and 1 <= len(rows) <= MAX_OBSERVATIONS, "EMPTY_OR_OVERSIZED_SAVE")
    require(any(row["kind"] not in ("session", "encounter", "verification")
                or row["kind"] == "encounter" and row["payload"]["mode"] in ("encounter", "guided")
                for row in rows), "EMPTY_LEARNING_SAVE")
    opened = datetime.fromisoformat(active["opened_at"])
    require(sum(row["kind"] == "session" for row in rows) <= 1, "DUPLICATE_SESSION_SUMMARY")
    for row in rows:
        validate_observation(row)
        require(row["session_id"] == payload["session_id"], "OBSERVATION_SESSION_MISMATCH")
        observed = datetime.fromisoformat(row["observed_at"])
        require(opened <= observed <= now and row["timezone"] == profile["timezone"],
                "OBSERVATION_CLOCK_SCOPE")
        for source in row["source_refs"] + ([row["payload"]["rubric_ref"]]
                                           if row["payload"].get("rubric_ref") else []):
            store.verify_source(source)
    ordered = sorted(rows, key=lambda row: datetime.fromisoformat(row["observed_at"]))
    originals = {}
    if any(row["kind"] == "correction" for row in ordered):
        prior, _ = _ledger(store, head)
        originals = {r["observation_id"]: r for r in prior}
    def read_source(src):
        return store.read_assessment_source(src)
    for row in ordered:
        if row["kind"] == "practice_attempt":
            validate_new_practice(row, read_source)
        elif row["kind"] == "correction":
            old = originals.get(row["payload"]["target_id"])
            if old and old["kind"] == "practice_attempt":
                replacement = {**old, "payload": row["payload"]["replacement"]}
                replacement.pop("sequence", None)
                validate_observation(replacement)
                if rubric := replacement["payload"].get("rubric_ref"):
                    store.verify_source(rubric)
                validate_new_practice(replacement, read_source)
        originals[row["observation_id"]] = row
    return ordered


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
        return _verify_receipt(store, path, existing, request)
    require(active is not None and active["session_id"] == payload["session_id"]
            and active["generation"] == payload["lock_generation"], "ACTIVE_SESSION_REQUIRED")
    require(active["generation"] <= payload["base_revision"] <= manifest["revision"], "STALE_REVISION")
    if not empty:
        validate_save_shape(payload)
    rows = [] if empty else _order_rows(store, head, payload, active, profile, now)
    files = {ACTIVE: canonical({"session": None})}
    manifest["revision"] += 1
    receipt = {
        "kind": request["operation"], "installation_id": manifest["installation_id"],
        "session_id": payload["session_id"], "save_id": payload["save_id"],
        "approved_digest": request["approved_digest"], "revision": manifest["revision"],
        "base_revision": manifest["revision"] - 1,
        "sequence": manifest["sequence"] + len(rows),
        "observations": [row["observation_id"] for row in rows],
        "counts": dict(Counter(row["kind"] for row in rows)),
        "schema_version": SCHEMA, "policy_version": POLICY["version"],
    }
    removed = set()
    rebuild = False
    if not empty:
        checkpoint = payload["checkpoint"]
        require(isinstance(checkpoint, str) and 1 <= len(checkpoint.strip()) <= 1000, "INVALID_CHECKPOINT")
        manifest["last_save"] = payload["save_id"]
        files[CHECKPOINT] = canonical({"checkpoint": {
            "session_id": payload["session_id"], "save_id": payload["save_id"], "next_action": checkpoint,
        }})
        receipt["checkpoint_digest"] = digest(checkpoint)
        candidate_receipt = receipt | {"path": path}
        rebuild = any(
            row["kind"] in ("correction", "verification", "curriculum")
            or row["kind"] == "error_assessment" and row["payload"].get("occurrence_id")
            for row in rows
        )
        rebuild |= record(store, head, PROJECTIONS, optional=True) != {"version": 2}
        if rebuild:
            prior, history = _ledger(store, head)
            require(len(prior) == manifest["sequence"], "LEDGER_COUNT_INTEGRITY")
            receipts = [*_receipt_index(store, head), candidate_receipt]
            combined = _add_history(files, history, prior, rows, manifest["sequence"])
            states, facts = _replay(combined, manifest["installation_id"])
            manifest["sequence"] = len(combined)
            _derived(files, manifest, states, history, receipts, facts,
                     now.astimezone(ZoneInfo(profile["timezone"])).date().isoformat())
        else:
            removed = _incremental_save(store, head, manifest, files, rows, candidate_receipt,
                                        now.astimezone(ZoneInfo(profile["timezone"])).date().isoformat())
    require(STATE_DOCUMENTS["manifest"].is_valid(manifest)
            and STATE_DOCUMENTS["receipt"].is_valid(receipt), "INVALID_SAVE_CANDIDATE")
    files[MANIFEST] = canonical(manifest)
    files[path] = canonical(receipt)
    published = store.publish(head, files, "Publish verified IELTS session", rebuild=rebuild, remove=removed)
    return _verify_receipt(store, path, receipt, request, expected_commit=published)


def process(store, request, installation_id, now):
    operation, payload = authorize(request, installation_id)
    if operation in ("sync", "sync_preview"):
        return store.sync(operation, payload, installation_id)
    head = store.head()
    if operation in ("due", "report", "errors") and payload["commit"] is not None:
        head = store.pinned_state(payload["commit"])
    manifest = checked_manifest(store, head, installation_id)
    if operation in ("due", "errors"):
        indexes = Reader(store.read_at_path, commit=head, directories=dict(manifest["indexes"]))
    if operation == "errors":
        return _error_history(store, indexes, payload)
    if operation == "report":
        return _report(store, head, manifest, payload)
    if operation == "due":
        result = indexes.ranked(payload["as_of"], topic=payload["topic"], include_early=payload["include_early"],
                                override_defer=payload["override_defer"], limit=payload["limit"], cursor=payload["cursor"])
        result["items"] = [{key: value for key, value in item.items() if key != "topics"}
                           for item in result["items"]]
        return {"status": "READ_ONLY", "results": result,
                "maintenance_through": manifest["maintenance_through"]}
    active = record(store, head, ACTIVE)["session"]
    if operation == "start":
        return _start(store, head, manifest, active, payload, now)
    profile = record(store, head, PROFILE)
    require(STATE_DOCUMENTS["profile"].is_valid(profile) and profile["installation_id"] == installation_id,
            "INVALID_PROFILE")
    if operation == "set_workload_default":
        return _set_workload_default(store, head, manifest, profile, payload)
    return _save(store, head, manifest, active, profile, payload, request, now, empty=operation == "close_empty")


def _report(store, head, manifest, payload):
    rows, history = _ledger(store, head)
    states, facts = _replay(rows, manifest["installation_id"])
    bounds = period_bounds(payload["as_of"], payload["period"], start=payload["start"], end=payload["end"])
    days = partition(facts, skill=payload["skill"], topic=payload["topic"],
                     knowledge_kind=payload["knowledge_kind"])
    limit = payload.get("score_limit", 10 if payload["skill"] in
                        ("reading", "listening", "writing", "speaking") else 0)
    result = aggregate(days, bounds=bounds, coverage=manifest["coverage"], include_scores=bool(limit))
    scores = result.pop("scores") if limit else []
    result["scores"] = []
    response = {"status": "READ_ONLY", "commit": head, "report": result,
                "current": current(states, as_of=payload["as_of"],
                                   maintenance_coverage=manifest["maintenance_through"],
                                   coverage=manifest["coverage"])}
    # Derived read-only skill evidence includes unscored attempts; no persisted schema change.
    from file_learning.q02_progress import skill_progress
    selected_facts = [f for f in facts if
                      (not payload["skill"] or f.get("skill")==payload["skill"] or payload["skill"] in f.get("skills",[]))
                      and (not payload["topic"] or payload["topic"] in f.get("topics",[]))
                      and (not payload["knowledge_kind"] or f.get("knowledge_kind")==payload["knowledge_kind"])]
    response["skill_progress"] = skill_progress(selected_facts, bounds=bounds,
                         target=record(store,head,PROFILE)["band_target"], coverage=manifest["coverage"])
    response["filters"] = {k: payload[k] for k in ("skill", "topic", "knowledge_kind")}
    response["installation_id"] = manifest["installation_id"]
    response["skill_progress"]["skill_filter"] = payload["skill"]
    if payload["skill"]:
        for name, summary in response["skill_progress"]["skills"].items():
            if name != payload["skill"]:
                summary["status"] = "NOT_REQUESTED"
    # Preserve bounded ordinary overview. Skill reports default to a first page;
    # explicit score_limit/score_cursor also work across skills.
    if limit:
        query = digest([head, {k: payload[k] for k in
                       ("as_of", "period", "start", "end", "skill", "topic", "knowledge_kind")}])
        offset = read_cursor(payload.get("score_cursor"), query)
        locators = {row["observation_id"]: loc for row, loc in history}
        # Dates sorted ascending, then committed order within each date.
        page, size = [], 0
        for item in scores[offset:offset + limit]:
            item = {**item, "exact_locator": locators[item["observation_id"]]}
            if len(canonical(item)) > 12000:
                item = {k: v for k, v in item.items()
                        if k not in ("sources", "rubric_ref", "limitations")}
                item["details_at_locator"] = True
            n = len(canonical(item)) + 1
            if size + n > 24000:
                break
            page.append(item)
            size += n
        end = offset + len(page)
        response["report"]["scores"] = page
        response["score_page"] = {"total": len(scores), "has_more": end < len(scores),
                                  "cursor": encode_cursor(query, end) if end < len(scores) else None}
    return response


def _error_history(store, indexes, payload):
    prefix = ["occurrence", payload["group_id"]] if payload["group_id"] else ["group"]
    query = digest([indexes.commit, prefix])
    offset = read_cursor(payload.get("cursor"), query)
    candidates = indexes.select("by_error", prefix, [*prefix, chr(0x10FFFF)])
    records, pages, size = [], {}, 0
    for position, (key, locator) in enumerate(candidates):
        if position < offset:
            continue
        if len(records) == payload["limit"]:
            break
        if locator is None:
            row = indexes.exact("error", key[-1])
            require(row is not None, "ERROR_INDEX_INTEGRITY")
            keep = ("knowledge_id", "skill", "classification", "status", "due", "verification",
                    "target", "occurrence_count", "recurrence_count", "last_occurrence_id")
            evidence = {name: row[name] for name in keep}
        else:
            path = locator["path"]
            require(re.fullmatch(r"progress/observations/[0-9]{12}\.jsonl", path), "HISTORY_PATH_SCOPE")
            if path not in pages:
                pages[path] = parse_jsonl(store.read(indexes.commit, path), max_bytes=MAX_FILE,
                                          max_records=MAX_OBSERVATIONS)
            event = pages[path][locator["line"]]
            require(event["observation_id"] == key[-1] and event["kind"] == "error_occurrence"
                    and event["payload"]["group_id"] == payload["group_id"], "ERROR_INDEX_INTEGRITY")
            evidence = event
            if len(canonical(event)) > 48_000:
                evidence = {"observation_id": key[-1], "local_date": key[-2], "exact_locator": locator}
        item_size = len(canonical(evidence)) + 1
        if size + item_size > 48_000:
            break
        records.append(evidence)
        size += item_size
    else:
        return {"status": "READ_ONLY", "commit": indexes.commit, "items": records,
                "has_more": False, "cursor": None}
    return {"status": "READ_ONLY", "commit": indexes.commit, "items": records,
            "has_more": True, "cursor": encode_cursor(query, offset + len(records))}


def _incremental_save(store, head, manifest, files, rows, receipt, as_of):
    indexes = Reader(store.read_at_path, commit=head, directories=dict(manifest["indexes"]))
    keys = defaultdict(set)
    seen = set()
    for row in rows:
        obs = row["observation_id"]
        prefix = ["observation", obs]
        require(obs not in seen and next(indexes.select("by_save", prefix, prefix), None) is None,
                "DUPLICATE_OBSERVATION")
        seen.add(obs)
        if target := identity(row):
            keys[target].add(row["local_date"])
        if row["kind"] == "error_assessment" and (linked := row["payload"].get("linked_grammar_id")):
            keys["grammar", linked].add(row["local_date"])
    original = {}
    for key, days in keys.items():
        prior = indexes.exact(*key)
        if prior is not None:
            prior = {**prior, "days": {}}
            for day in days:
                day_record = record(store, head, review_day_path(day, *key), optional=True)
                if day_record is not None:
                    prior["days"][day] = day_record
            original[key] = prior
    states, facts, local_observations = dict(original), [], {}
    for row in rows:
        if row["kind"] == "error_assessment" and (occurrence := row["payload"].get("occurrence_id")):
            require(occurrence in local_observations
                    and local_observations[occurrence]["kind"] == "error_occurrence"
                    and identity(local_observations[occurrence]) == identity(row),
                    "ERROR_LINK_REQUIRES_REPLAY")
        key = identity(row)
        before = states.get(key)
        apply_event(states, row, manifest["installation_id"])
        facts.append(fact(row, before, states.get(key)))
        local_observations[row["observation_id"]] = row
    updates = {key: (original.get(key), after) for key, after in states.items() if original.get(key) != after}
    for key, (_, after) in updates.items():
        for day, evidence in after["days"].items():
            files[review_day_path(day, *key)] = canonical(evidence)
    history = []
    _add_history(files, history, [], rows, manifest["sequence"])
    manifest["sequence"] += len(rows)
    generated, removed = _edit_indexes(store, indexes, manifest, updates, history, (receipt,))
    files.update(generated)
    overview = record(store, head, OVERVIEW)
    merge_save(overview["history"], facts, updates)
    _overview_deltas(overview, manifest, updates, indexes=indexes, as_of=as_of)
    files[OVERVIEW] = canonical(overview)
    return removed


def _edit_indexes(store, indexes, manifest, updates, history, receipts=()):
    builder = Builder()
    edits = defaultdict(dict)
    buckets = defaultdict(dict)
    for (domain, kid), (before, after) in updates.items():
        buckets[state_bucket(domain, kid)][(kid,)] = (True, {
            field: value for field, value in after.items() if field != "days"
        })
        old = {(name, tuple(key)): value for name, key, value in state_entries(before, None)
               if name != "by_id"} if before else {}
        new = {(name, tuple(key)): value for name, key, value in state_entries(after, None)
               if name != "by_id"}
        for member in old.keys() | new.keys():
            if member not in old or member not in new or old[member] != new[member]:
                name, key = member
                edits[name][key] = (member in new, new.get(member))
    for bucket, modifications in buckets.items():
        alias_path = f"progress/state-roots/{bucket}.json"
        current_ref = record(store, indexes.commit, alias_path, optional=True)
        domain = bucket.split("/")[0]
        if current_ref is None:
            for (member,) in modifications:
                current_ref = indexes.state_ref(domain, member)
                if current_ref is not None:
                    break
        else:
            require(current_ref["path"].startswith(f"progress/state/{bucket}/"),
                    "INDEX_LOCATOR_INTEGRITY")
        candidate_ref = builder.update(indexes, f"progress/state/{bucket}", current_ref, modifications)
        builder.files[alias_path] = canonical(candidate_ref)
        for (existing,), _ in indexes.walk(current_ref):
            edits["by_id"][tuple(state_index_key(domain, existing))] = (True, candidate_ref)
        for (member,) in modifications:
            edits["by_id"][tuple(state_index_key(domain, member))] = (True, candidate_ref)
    for name, index_key, value in history_entries(history, receipts):
        edits[name][tuple(index_key)] = (True, value)
    for name, changes in edits.items():
        manifest["indexes"][name] = builder.update(
            indexes, f"progress/indexes/{name}", manifest["indexes"][name], changes,
        )
    return builder.files, builder.removed - builder.files.keys()


def _overview_deltas(overview, manifest, updates, *, indexes, as_of):
    current_view = overview["current"]
    if current_view["as_of"] != as_of:
        # The Reader is pinned to the pre-publication snapshot. Walk each unique
        # state bucket once rather than repeating O(N log N) exact lookups.
        states, buckets = {}, {}
        for key, ref in indexes.select("by_id"):
            domain, kid = key[0], key[-1]
            require(ref is not None, "OVERVIEW_INDEX_INTEGRITY")
            bucket_key = (ref["path"], ref["sha256"])
            members = buckets.get(bucket_key)
            if members is None:
                members = {}
                for (member,), state in indexes.walk(ref):
                    require(state["domain"] == domain and state["knowledge_id"] == member,
                            "INDEX_LOCATOR_INTEGRITY")
                    members[member] = state
                buckets[bucket_key] = members
            state = members.get(kid)
            require(state is not None, "OVERVIEW_INDEX_INTEGRITY")
            states[domain, kid] = state
        states.update({key: after for key, (_, after) in updates.items()})
        overview["current"] = current(states, as_of=as_of,
                                      maintenance_coverage=manifest["maintenance_through"],
                                      coverage=manifest["coverage"])
        overview["revision"] = manifest["revision"]
        return
    current_view["maintenance_coverage"] = manifest["maintenance_through"]
    current_view["coverage"] = manifest["coverage"]
    for key, (before, after) in updates.items():
        domain = after["domain"]
        old = current({key: before}, as_of=as_of)["domains"][domain] if before else {}
        new = current({key: after}, as_of=as_of)["domains"][domain]
        group = current_view["domains"].setdefault(domain, {})
        for field in old.keys() | new.keys():
            group[field] = group.get(field, 0) - old.get(field, 0) + new.get(field, 0)
            if group[field] == 0 and (field.startswith(("level_", "stage_"))
                                      or field in ("unscheduled", "due", "overdue", "deferred")):
                del group[field]
        # current() emits overdue=0 when due items exist but none are overdue.
        if group.get("due", 0):
            group.setdefault("overdue", 0)
    overview["revision"] = manifest["revision"]


def _maintenance_overview(overview, manifest, updates, count, *, indexes, as_of):
    history = overview["history"]
    history["counts"]["decay"] = history["counts"].get("decay", 0) + count
    history["decay_lapses"] += count
    history["lapses"] += count
    history["lapse_items"] += sum(before["lapse_count"] == 0 for before, _ in updates.values())
    _overview_deltas(overview, manifest, updates, indexes=indexes, as_of=as_of)
    return overview


def maintain(store, installation_id, now):
    head = store.head()
    manifest = checked_manifest(store, head, installation_id)
    profile = record(store, head, PROFILE)
    require(STATE_DOCUMENTS["profile"].is_valid(profile) and profile["installation_id"] == installation_id,
            "INVALID_PROFILE")
    require(profile["maintenance_authorized"] is True, "MAINTENANCE_NOT_AUTHORIZED")
    local = now.astimezone(ZoneInfo(profile["timezone"]))
    as_of = local.date().isoformat()
    if local.strftime("%H:%M") < POLICY["maintenance_local_time"]:
        return {"status": "BEFORE_SCHEDULE", "commit": head}
    indexes = Reader(store.read_at_path, commit=head, directories=dict(manifest["indexes"]))
    candidate_refs = indexes.select("by_decay_date", upper=[as_of, chr(0x10FFFF)])
    rows, updates = [], {}
    for (_, domain, kid), candidate in candidate_refs:
        state = indexes.exact(domain, kid)
        require(state["cycle"]["id"] == candidate["cycle"]
                and state["cycle"]["applied"] + 1 == candidate["ordinal"], "DECAY_INDEX_MISMATCH")
        updated, events = decay(state, as_of=as_of, installation_id=installation_id)
        require(events, "DECAY_INDEX_MISMATCH")
        updates[domain, kid] = (state, updated)
        rows.extend({**event, "recorded_at": now.isoformat(), "schema_version": SCHEMA} for event in events)
        if len(updates) >= DECAY_ITEMS_PER_BATCH:
            break
    more = next(candidate_refs, None) is not None
    if not rows:
        return {"status": "NO_CHANGES", "commit": head, "as_of": as_of}
    files, history = {}, []
    marker = record(store, head, PROJECTIONS, optional=True)
    rebuild = marker is None or marker.get("version") == 1
    manifest["revision"] += 1
    if not more:
        manifest["maintenance_through"] = as_of
    if rebuild:
        prior, history = _ledger(store, head)
        combined = _add_history(files, history, prior, rows, manifest["sequence"])
        manifest["sequence"] = len(combined)
        states, facts = _replay(combined, installation_id)
        _derived(files, manifest, states, history, _receipt_index(store, head), facts, as_of)
        removed = set()
    else:
        _add_history(files, history, [], rows, manifest["sequence"])
        manifest["sequence"] += len(rows)
        generated, removed = _edit_indexes(store, indexes, manifest, updates, history)
        files.update(generated)
        overview = _maintenance_overview(record(store, head, OVERVIEW), manifest, updates, len(rows),
                                         indexes=indexes, as_of=as_of)
        files[OVERVIEW] = canonical(overview)
    files[MANIFEST] = canonical(manifest)
    published = store.publish(head, files, "Apply IELTS mastery decay", rebuild=rebuild, remove=removed)
    require(record(store, published, MANIFEST) == manifest, "PUBLICATION_UNCERTAIN")
    return {"status": "MAINTAINED", "count": len(rows), "commit": published, "has_more": more, "as_of": as_of}
