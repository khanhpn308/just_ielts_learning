"""Exact lexical evidence for the isolated P06.3 adapter."""
import json
import subprocess
from pathlib import Path
from uuid import UUID, uuid5

from contract import FORMAT, wire
from jsonschema import Draft202012Validator
from lexical import NORMALIZER, lexical_identity
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs/learner-state"
PIN = "6d94fba4447b42eda8d2b9a782525a875258db16"
POLICY = "learning-policy-v1"
ERROR_POLICY = "p03-synthetic-v1"
ERROR_SIGNATURE_VERSION = "p03-synthetic-category-v1"
EXPLICIT_ERROR_SIGNATURE_VERSION = "explicit-group-v1"
ERROR_SCOPE = "OBJECTIVE_ERROR_OBSERVED"
ERROR_QUESTION_TYPE = "contextual_cloze"
ITEM = "VOC-AUTH-EDU-001"
TRACK = "EVU-ADV"
UNIT = "EVU-ADV-U001"
TOPIC = "education_and_learning"
EXERCISE = "EX-AUTH-VOC-EDU-01"
QUESTION = 3
ACTIVITY = f"{EXERCISE}:{QUESTION}"
READING = "PASSAGE-AUTH-RD01"
READING_SLOT = "Q-AUTH-RD01-001"
READING_ACTIVITY = f"{READING}:1"
EVIDENCE_NOTE = "p06-3-authored-exact-form-v1"
MAX_DOCUMENT = 8192
SCOPES = {
    "ITEM_INTRODUCED": "LEXICAL_INTRODUCTION",
    "ITEM_REENCOUNTERED": "LEXICAL_ENCOUNTER",
    "ITEM_ASSESSED": "OBJECTIVE_EXACT_FORM",
}
schema = json.loads((DOCS / "p06/p06-3/schemas/v1/evidence.schema.json").read_bytes())
p01 = (json.loads(path.read_bytes()) for path in (DOCS / "p01/schemas/v1").glob("*.json"))
registry = Registry().with_resources((s["$id"], Resource.from_contents(s)) for s in [schema, *p01])
validators = {
    key: Draft202012Validator({"$ref": schema["$id"] + "#/$defs/" + key}, registry=registry, format_checker=FORMAT)
    for key in ("capture", "proposal", "validated", "result")
}


class Rejected(ValueError):
    def __init__(self, code, status="REJECTED"):
        super().__init__(code)
        self.result = {"status": status, "code": code}


def check_shape(name, doc):
    try:
        if len(wire(doc)) <= MAX_DOCUMENT and validators[name].is_valid(doc):
            return
    except (ValueError, TypeError, UnicodeError, RecursionError):
        pass
    raise Rejected("INVALID_PROPOSAL")


def unique(rows):
    if len(rows) != 1:
        raise Rejected("LEXICAL_IDENTITY_MISMATCH")
    return rows[0]


def event_id(observation_id):
    return str(uuid5(UUID(observation_id), "p06-3:bound-event:v1"))


class Catalog:
    """One reviewed authored item and slot. Read only immutable blobs at PIN."""

    def __init__(self, root=ROOT):
        self.root = root
        index = self.load("indexes/vocabulary_index.json")
        entry = index["entries"][ITEM]
        material = self.load(entry["material_file"])
        record = unique([row for row in material["items"] if row["item_id"] == ITEM])
        fields = ("expression", "pos", "sense_key")
        identity = tuple(record[field] for field in fields)
        if (identity != tuple(entry[field] for field in fields)
                or entry["topic"] != TOPIC or material["topic_id"] != TOPIC
                or index["authorization"] != "authorized_original"
                or material["authorization"] != "authorized_original"
                or material["module"] != "vocabulary"
                or record["verification_status"] != "tutor_verified"
                or not record["meaning_vi"]
                or record["topics"] != [TOPIC]):
            raise Rejected("LEXICAL_IDENTITY_MISMATCH")
        self.normalized, self.key = lexical_identity(*identity)
        compatible = [key for key, row in index["entries"].items() if all(row.get(f) for f in fields)
                      and lexical_identity(*(row[f] for f in fields))[1] == self.key]
        if compatible != [ITEM]:
            raise Rejected("LEXICAL_IDENTITY_MISMATCH")
        track = self.load("curriculum/tracks.json")["tracks"][TRACK]
        library = self.load("indexes/library_units.json")["sources"][TRACK]
        catalog = self.load(library["file"], lines=True)
        origin = unique([row for row in record["sources"] if (row["source_id"], row["unit_key"]) == (TRACK, UNIT)])
        unit = unique([row for row in catalog if row["unit_key"] == UNIT])
        if (UNIT not in track["units"] or unit["source_id"] != TRACK or unit["title"] != origin["unit_title"]
                or TOPIC not in self.load("curriculum/topics.json")):
            raise Rejected("LEXICAL_IDENTITY_MISMATCH")
        lesson = self.load(entry["exercise_file"])
        exercise = unique([row for row in lesson["exercises"] if row["exercise_id"] == EXERCISE])
        question = unique([row for row in exercise["items"] if row["num"] == QUESTION])
        if (lesson["module"] != "vocabulary" or lesson["topic_id"] != TOPIC
                or exercise["exercise_type"] != "contextual_cloze" or not exercise["hidden_key"]):
            raise Rejected("LEXICAL_IDENTITY_MISMATCH")
        self.answer_file = entry["answer_key_file"]
        self.prompt = question["prompt"]
        self.expression = record["expression"]
        self.source = {
            "ref_kind": "corpus", "repository": "khanhpn308/just_ielts_learning", "commit_sha": PIN,
            "source_path": entry["material_file"], "source_id": ITEM, "item_id": ITEM,
            "unit_key": UNIT, "verification": "verified",
        }
        self.introduction = {
            **dict(zip(fields, identity, strict=True)), "entry_key": self.key,
            "normalized_expression": self.normalized, "normalization_version": NORMALIZER,
            "kind": "vocabulary", "meaning_vi": record["meaning_vi"], "schedule_requested": True,
        }

    def load(self, path, *, lines=False):
        # Only use repository-owned paths read from the pinned indexes and Git objects.
        result = subprocess.run(["git", "show", f"{PIN}:{path}"], cwd=self.root, timeout=5,
                                capture_output=True, check=True)
        return [json.loads(line) for line in result.stdout.splitlines()] if lines else json.loads(result.stdout)

    def reading_prompt(self):
        items = self.load("indexes/skills_index.json")["skills"]["reading"]["items"]
        row = unique([item for item in items if item["passage_id"] == READING])
        passage = self.load(row["passage_file"])
        questions = self.load(row["question_file"])
        question, instructions = unique([
            (question, group["instructions"]) for group in questions["groups"] for question in group["questions"]
            if (question["question_id"], question["number"]) == (READING_SLOT, 1)
        ])
        if (passage["passage_id"] != READING or questions["passage_id"] != READING
                or row["grading_scope"] != "QUALITATIVE_SELF_CHECK_ONLY"):
            raise Rejected("EVIDENCE_BINDING_MISMATCH")
        source = {"ref_kind": "corpus", "repository": self.source["repository"], "commit_sha": PIN,
                  "source_path": row["question_file"], "source_id": READING, "question_id": READING_SLOT,
                  "verification": "verified"}
        prompt = {"passage": passage["paragraphs"], "question": question["prompt"], "instructions": instructions}
        return source, prompt

    def objective_outcome(self, response, mode):
        # The private validator reads this slot only after an actual eligible response.
        key = self.load(self.answer_file)
        row = unique([row for row in key["answer_keys"] if row["exercise_id"] == EXERCISE])
        if row["verification_status"] != "tutor_verified" or row["answers"].get(str(QUESTION)) != self.expression:
            raise Rejected("SEMANTIC_VALIDATION_UNAVAILABLE", "PENDING")
        try:
            form, _ = lexical_identity(response, self.introduction["pos"], self.introduction["sense_key"])
        except ValueError:
            raise Rejected("SEMANTIC_VALIDATION_UNAVAILABLE", "PENDING") from None
        if form == self.normalized:
            return ("assisted" if mode == "assisted" else "recalled"), False
        # shortcut: only explicit non-recall or the reviewed wrong inflection, add reviewed slot rules for more items.
        if form == "cramming":
            return "failed", True
        if form in {"i don't know", "không nhớ"}:
            return "failed", False
        raise Rejected("SEMANTIC_VALIDATION_UNAVAILABLE", "PENDING")


def error_payload(observation_id, group_id, category, *, policy=ERROR_POLICY, catalog=None, response=None):
    """Explicit group selection; no automatic grouping or cause inference."""
    if not isinstance(group_id, str) or str(UUID(group_id)) != group_id:
        raise ValueError("ERROR_GROUP_REQUIRED")
    if not isinstance(category, str) or not category or ":" in category:
        raise ValueError("ERROR_CATEGORY_REQUIRED")
    if policy not in {ERROR_POLICY, POLICY}:
        raise ValueError("ERROR_POLICY_REQUIRED")
    payload = {
        "error_id": event_id(observation_id), "group_id": group_id,
        "error_signature": ":".join(("vocabulary", category, ERROR_QUESTION_TYPE)),
        "signature_version": ERROR_SIGNATURE_VERSION, "skill": "vocabulary",
        "category": category, "question_type": ERROR_QUESTION_TYPE,
        "observed_evidence": EVIDENCE_NOTE,
    }
    if policy == POLICY:
        # Persist only the reviewed canonical wrong form and pinned correction,
        # never arbitrary raw answer text or an inferred cause.
        if catalog is None or catalog.objective_outcome(response, "independent") != ("failed", True):
            raise ValueError("ERROR_MISMATCH_REQUIRED")
        form, _ = lexical_identity(response, catalog.introduction["pos"], catalog.introduction["sense_key"])
        payload.update(error_signature=group_id, signature_version=EXPLICIT_ERROR_SIGNATURE_VERSION,
                       original_answer=form, verified_correction=catalog.expression)
    return payload


def exact_record(catalog, captured, proposal, introduction):
    check_shape("proposal", proposal)
    obs, event = captured["observation"], proposal["event"]
    expected = event_id(obs["observation_id"])
    common = ("session_id", "source", "observed_at", "local_date", "timezone", "utc_offset_seconds")
    error_only = event["event_type"] == "ERROR_OBSERVED" and (
        event["policy_version"] == ERROR_POLICY or (event["policy_version"] == POLICY
        and event["payload"].get("signature_version") == EXPLICIT_ERROR_SIGNATURE_VERSION))
    if (event.get("event_id") != expected or (event["policy_version"] != POLICY and not error_only)
            or any(event.get(key) != obs[key] for key in common)
            or event.keys() & {"import_id", "correction_of_event_id"}):
        raise Rejected("EVIDENCE_BINDING_MISMATCH")
    kind, payload = event["event_type"], event["payload"]
    actual = captured.get("response")
    if kind == "ATTEMPT_RECORDED" and actual:
        grading_fields = {"correct", "total", "rubric_scores"}
        if (payload.keys() & grading_fields or payload["assessment_status"] not in {"unassessed", "qualitative"}
                or any(row.get("outcome") in {"correct", "incorrect"} or row["verification"] == "verified"
                       for row in payload["items"])):
            raise Rejected("SEMANTIC_VALIDATION_UNAVAILABLE", "PENDING")
        if (obs["activity_ref"] != READING_ACTIVITY
                or (payload["skill"], payload["scope"], payload["evidence_medium"], payload["attempt_id"]) !=
                ("reading", READING_ACTIVITY, "text", obs["observation_id"])
                or "duration_seconds" in payload
                or len(payload["items"]) != 1
                or payload["items"][0] != {"item_id": READING_SLOT, "verification": "unverified", "outcome": "observed"}):
            raise Rejected("EVIDENCE_BINDING_MISMATCH")
        # P01 has no unknown exposure value. Keep the actual attempt outside committed metrics.
        raise Rejected("EXPOSURE_UNRESOLVED", "PENDING")
    if error_only:
        if (obs["action"] != "submit" or obs["activity_ref"] != ACTIVITY
                or obs["source"] != catalog.source or obs["mode"] not in {"independent", "assisted"}
                or not actual or introduction is None):
            raise Rejected("EVIDENCE_BINDING_MISMATCH")
        try:
            exact = error_payload(obs["observation_id"], payload["group_id"], payload["category"],
                                  policy=event["policy_version"], catalog=catalog, response=actual)
        except (KeyError, TypeError, ValueError):
            raise Rejected("INVALID_PROPOSAL") from None
        if payload != exact:
            raise Rejected("EVIDENCE_BINDING_MISMATCH")
        if catalog.objective_outcome(actual, obs["mode"]) != ("failed", True):
            raise Rejected("SEMANTIC_VALIDATION_UNAVAILABLE", "PENDING")
        record = {"version": "p06-3-evidence-v1", "scope": ERROR_SCOPE, "observation": obs,
                  "event": event, "introduction_event_id": introduction, "eligible": False}
        check_shape("validated", record)
        return record
    if kind == "ERROR_OBSERVED" and actual and obs["mode"] in {"independent", "assisted"}:
        if payload["skill"] != "vocabulary" or payload.get("original_answer", actual) != actual:
            raise Rejected("EVIDENCE_BINDING_MISMATCH")
        if (not payload.keys() & {"verified_cause", "cause_evidence", "verified_correction", "retest_due"}
                and catalog.objective_outcome(actual, obs["mode"])[1]):
            raise Rejected("MISMATCH_OBSERVED", "PENDING")
        raise Rejected("SEMANTIC_VALIDATION_UNAVAILABLE", "PENDING")
    if kind in {"SESSION_OPENED", "UNIT_PROGRESS_UPDATED", "TOPIC_PROGRESS_UPDATED"}:
        if (kind, obs["action"]) in {("SESSION_OPENED", "open"), ("UNIT_PROGRESS_UPDATED", "activity"),
                                     ("TOPIC_PROGRESS_UPDATED", "activity")}:
            claimed = {"track_id": TRACK, "unit_key": UNIT, "topic_id": TOPIC}
            if (all(payload.get(key, value) == value for key, value in claimed.items())
                    and payload.get("status") != "completed"):
                raise Rejected("ACTIVITY_OBSERVED", "PENDING")
        raise Rejected("EVENT_UNSUPPORTED", "PENDING")
    if kind not in SCOPES:
        raise Rejected("EVENT_UNSUPPORTED", "PENDING")
    if obs["source"] != catalog.source or payload["entry_key"] != catalog.key:
        raise Rejected("LEXICAL_IDENTITY_MISMATCH")
    if kind == "ITEM_INTRODUCED" and obs["action"] == "introduce":
        if payload != catalog.introduction:
            raise Rejected("LEXICAL_IDENTITY_MISMATCH")
        introduction = expected
    elif kind == "ITEM_REENCOUNTERED" and obs["action"] == "encounter":
        if payload["evidence_type"] != "authored-reencounter":
            raise Rejected("LEXICAL_IDENTITY_MISMATCH")
    elif kind == "ITEM_ASSESSED" and obs["action"] == "submit" and actual:
        if obs["mode"] not in {"independent", "assisted"}:
            raise Rejected("INDEPENDENCE_UNVERIFIED", "PENDING")
        if payload["new_context"] or payload["outcome"] == "productive":
            raise Rejected("SEMANTIC_VALIDATION_UNAVAILABLE", "PENDING")
        outcome, _ = catalog.objective_outcome(actual, obs["mode"])
        if payload != {"entry_key": catalog.key, "outcome": outcome, "new_context": False,
                       "assessment_kind": "review", "assistance": "hint" if obs["mode"] == "assisted" else "none",
                       "evidence": EVIDENCE_NOTE}:
            raise Rejected("ASSESSMENT_CLAIM_MISMATCH")
    else:
        raise Rejected("OBSERVATION_REQUIRED")
    if introduction is None:
        raise Rejected("INTRODUCTION_REQUIRED")
    record = {"version": "p06-3-evidence-v1", "scope": SCOPES[kind], "observation": obs,
              "event": event, "introduction_event_id": introduction, "eligible": True}
    check_shape("validated", record)
    return record
