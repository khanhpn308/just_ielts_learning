"""Pinned authored catalog for study-save qualification; not a write authority."""
from types import MappingProxyType
from copy import deepcopy
from pinned_catalog import PinnedBlobs, PIN as PILOT_PIN, CatalogDenied
from lexical import lexical_identity, NORMALIZER

PIN = "7b45b9194c8d1a7412e7a5c9bd7a109bd2ea3dae"
BLOBS = MappingProxyType({
    "indexes/vocabulary_index.json": "d2d816c4a0a07a6cdd6aff7c489ba5a8e673736c",
    "indexes/collocations_index.json": "9c9166a47ce58d556340b5e0131c9904b3764f68",
    "indexes/library_units.json": "0ffc166a2cbde799a8ae688f8ebb5e10d20dc043",
    "curriculum/tracks.json": "bbd5e88668fea6dbbf9d80b662910059250ab84a",
    "curriculum/topics.json": "2e9bd5571826c5f88d673faab2d10ea272849555",
    "knowledge/vocabulary/topics/education_and_learning.json": "5baf10dc9cec27d77dd0ffc8333576fe48308893",
    "knowledge/vocabulary/topics/work_and_careers.json": "45e3dc52617c1495b2059815d6d4366f181369f1",
    "knowledge/vocabulary/topics/environment_and_climate.json": "09acc02c8dbbd70bc2d3faf366e17fb4110315e1",
    "knowledge/vocabulary/topics/academic_language.json": "51eb64034b0de42fd57b0ff9b18e801684135022",
    "knowledge/collocations/topics/academic_language.json": "0e35e62d5347b7a50ee7d8baea8a0d7f6ffa0fe8",
    "knowledge/collocations/topics/education_and_learning.json": "adf735faefa07acf239161c922fa692b4634c2a5",
    "knowledge/collocations/topics/environment_and_climate.json": "416f783976e185fb54daf911004b1a702d45f6fb",
    "knowledge/collocations/topics/work_and_careers.json": "843f8165753821125cfabc07f947ef64bc8a8be7",
    "curriculum/units/EVU-ADV.jsonl": "b3434c1ffbe920d79342bc48c080d35daa4b6383",
    "curriculum/units/EVU-B2.jsonl": "b7d2d8ac1d7ff685d023496d7366fc78127deee7",
    "curriculum/units/ECI-INT.jsonl": "73bff91e2a712798ccb285b6d1d88087bc4b8cdb",
    "curriculum/units/AVU.jsonl": "b41be7ca0a657795bdd3157854fad6f06b4d71b7",
    "curriculum/units/ECI-ADV.jsonl": "425f36bf8c1552c0e08ff76d8e4b24dffe99a474",
    "curriculum/units/NB-PARA.jsonl": "cdff63d0c4833ace6700b5c234101b36d5a00a00",
    "curriculum/units/IVU-65.jsonl": "3a0154572f52f3426d59f03564aae8d40607ba25"
})


# Explicit mapping reviewed against pinned components, grammatical type, contextual
# example, meaning and usage warning in each authored source record. Do not infer
# new identities at runtime. Three same-expression/same-sense cross-kind aliases
# are withheld rather than silently merging or assigning artificial senses.
COLLOCATION_MAPPING = MappingProxyType({
    "COL-AUTH-ACA-001": [
        "exacerbate existing inequalities",
        "verb + adjective + noun",
        "verb phrase",
        "worsen existing inequalities"
    ],
    "COL-AUTH-ACA-002": [
        "bridge the disparity between",
        "verb + noun + preposition",
        "verb phrase",
        "narrow a disparity between groups"
    ],
    "COL-AUTH-EDU-001": [
        "acquire knowledge of",
        "verb + noun + preposition",
        "verb phrase",
        "gain knowledge of a specific field"
    ],
    "COL-AUTH-EDU-002": [
        "secure a place at university",
        "verb + noun + preposition",
        "verb phrase",
        "obtain university admission"
    ],
    "COL-AUTH-EDU-004": [
        "cram for an exam",
        "verb + preposition + noun",
        "verb phrase",
        "study intensively shortly before an examination"
    ],
    "COL-AUTH-WRK-001": [
        "hold a high-powered job",
        "verb + adjective + noun",
        "verb phrase",
        "occupy an influential job"
    ],
    "COL-AUTH-WRK-004": [
        "derive job satisfaction from",
        "verb + noun + preposition",
        "verb phrase",
        "obtain work fulfilment from a cause"
    ],
    "COL-AUTH-ENV-001": [
        "mitigate the effects of",
        "verb + noun + preposition",
        "verb phrase",
        "reduce harmful effects of a phenomenon"
    ],
    "COL-AUTH-ENV-002": [
        "shrink one's carbon footprint",
        "verb + noun phrase",
        "verb phrase",
        "reduce one's greenhouse gas emissions"
    ]
})
KIND_CONFLICTS = MappingProxyType({
    "COL-AUTH-EDU-003": "VOC-AUTH-EDU-008",
    "COL-AUTH-WRK-002": "VOC-AUTH-WRK-002",
    "COL-AUTH-WRK-003": "VOC-AUTH-WRK-003"
})

def unique(rows):
    if len(rows) != 1:
        raise CatalogDenied("STUDY_SOURCE_NOT_UNIQUE")
    return rows[0]

class StudyCatalog:
    def __init__(self, root):
        load = PinnedBlobs(root, allowlist=BLOBS).load
        vocabulary = load("indexes/vocabulary_index.json")
        collocations = load("indexes/collocations_index.json")
        library = load("indexes/library_units.json")["sources"]
        tracks = load("curriculum/tracks.json")["tracks"]
        topics = load("curriculum/topics.json")
        if any(x["authorization"] != "authorized_original" for x in (vocabulary, collocations)):
            raise CatalogDenied("STUDY_AUTHORIZATION_DENIED")
        self._records = {}
        identities = {}
        def add(item_id, path, topic, row, kind, indexed=None):
            doc = load(path)
            if (doc["authorization"] != "authorized_original" or doc["topic_id"] != topic
                    or topic not in topics or topic not in row["topics"]
                    or doc["module"] != ("vocabulary" if kind == "vocabulary" else "collocations")
                    or item_id in self._records or not row.get("expression") or not row.get("meaning_vi")):
                raise CatalogDenied("STUDY_SOURCE_MISMATCH")
            origin = unique(row["sources"])
            track, unit = origin["source_id"], origin["unit_key"]
            unit_row = unique([u for u in load(library[track]["file"], lines=True) if u["unit_key"] == unit])
            if (unit_row["source_id"] != track or (origin.get("unit_title") is not None and unit_row["title"] != origin["unit_title"])
                    or unit not in tracks[track]["units"]):
                raise CatalogDenied("STUDY_UNIT_MISMATCH")
            source = {"ref_kind": "corpus", "repository": "khanhpn308/just_ielts_learning",
                      "commit_sha": PILOT_PIN if item_id == "VOC-AUTH-EDU-001" else PIN,
                      "source_path": path, "source_id": item_id, "item_id": item_id,
                      "unit_key": unit, "verification": "verified"}
            reason, intro = None, None
            if row["verification_status"] != "tutor_verified":
                reason = "SOURCE_VERIFICATION_PENDING"
            elif kind == "collocation" and item_id in KIND_CONFLICTS:
                alias = self._records[KIND_CONFLICTS[item_id]]
                if alias["expression"] != row["expression"]:
                    raise CatalogDenied("STUDY_ALIAS_MISMATCH")
                reason = "CROSS_KIND_IDENTITY_CONFLICT"
            elif kind == "collocation" and item_id not in COLLOCATION_MAPPING:
                reason = "COLLOCATION_IDENTITY_MAPPING_REQUIRED"
            else:
                fields = ("expression", "pos", "sense_key")
                if kind == "collocation":
                    expression, form, pos, sense = COLLOCATION_MAPPING[item_id]
                    if (row["expression"], row["collocation_type"]) != (expression, form) or not row.get("components") or not row.get("context_sentence"):
                        raise CatalogDenied("STUDY_MAPPING_SOURCE_MISMATCH")
                    identity = (expression, pos, sense)
                else:
                    identity = tuple(row[k] for k in fields)
                if indexed is not None and identity != tuple(indexed[k] for k in fields):
                    raise CatalogDenied("STUDY_INDEX_MISMATCH")
                normalized, key = lexical_identity(*identity)
                if key in identities:
                    raise CatalogDenied("STUDY_LEXICAL_COLLISION")
                identities[key] = item_id
                intro = {**dict(zip(fields, identity, strict=True)), "entry_key": key,
                         "normalized_expression": normalized, "normalization_version": NORMALIZER,
                         "kind": kind, "meaning_vi": row["meaning_vi"], "schedule_requested": True}
            self._records[item_id] = {"item_id": item_id, "kind": kind, "expression": row["expression"],
                "meaning_vi": row["meaning_vi"], "topic": topic, "source_status": row["verification_status"],
                "source": source if reason is None else None, "introduction": intro, "pending_reason": reason,
                "identity_conflict_with": KIND_CONFLICTS.get(item_id)}
        for item_id, entry in vocabulary["entries"].items():
            path, topic = entry["material_file"], entry["topic"]
            row = unique([x for x in load(path)["items"] if x["item_id"] == item_id])
            add(item_id, path, topic, row, "vocabulary", entry)
        for topic, entry in collocations["topics"].items():
            path = entry["material_file"]
            rows = load(path)["collocations"]
            if set(entry["item_ids"]) != {x["collocation_id"] for x in rows}:
                raise CatalogDenied("STUDY_INDEX_MISMATCH")
            for row in rows:
                add(row["collocation_id"], path, topic, row, "collocation")

    def resolve(self, item_id):
        if item_id not in self._records:
            raise CatalogDenied("STUDY_ITEM_UNLISTED")
        return deepcopy(self._records[item_id])

    def inventory(self):
        return [self.resolve(key) for key in sorted(self._records)]
