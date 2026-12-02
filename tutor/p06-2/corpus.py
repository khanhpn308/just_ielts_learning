"""Reference filesystem adapter for the pinned, separately authorized corpus."""
import json
import re
from itertools import islice
from pathlib import Path

from feedback import (
    AssessmentMode,
    Exercise,
    LearnerTurn,
    ObservedSubmission,
    Slot,
    Stage,
    Submission,
    normalize,
    solution_request,
    transition,
)
from retrieval import ReadFailure
from routing import INTENTS


class Corpus:
    def __init__(self, root, ref, *, private_projection=False):
        if not ref:
            raise ValueError("pin the corpus ref")
        self.root = Path(root).resolve()
        self.ref = ref
        self.private_projection = private_projection

    def path(self, relative):
        candidate = Path(relative)
        permitted = {"indexes", "curriculum", "rules", "principles", "knowledge", "library", "sources"}
        if (candidate.is_absolute() or ".." in candidate.parts or not candidate.parts
                or candidate.parts[0] not in permitted | {"ROADMAP.md"}):
            raise ReadFailure("SOURCE_PATH_OUTSIDE_CORPUS")
        path = (self.root / relative).resolve()
        if not path.is_relative_to(self.root / candidate.parts[0]) or not path.is_file():
            raise ReadFailure(f"SOURCE_UNAVAILABLE: {relative}")
        return path

    def load(self, relative):
        try:
            return json.loads(self.path(relative).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ReadFailure(f"SOURCE_UNAVAILABLE: {relative}") from exc

    def resolve(self, intent, *, mode=None):
        if mode is not AssessmentMode.CLEAR:
            return {"status": "ASSESSMENT_CONTEXT_REQUIRED", "stage": Stage.AWAITING_RESPONSE}
        if INTENTS.get(intent.name, {}).get("route") not in {"corpus", "evidence"}:
            return {"status": "UNSUPPORTED_ROUTE"}
        self.load("indexes/request_router.json")
        availability = self.load("indexes/availability.json")
        if intent.name == "VIEW_ROADMAP":
            paths = ["ROADMAP.md", "curriculum/tracks.json", "indexes/availability.json"]
            return {"status": "STATIC_CURRICULUM", "ref": self.ref, "sources": self._text(paths)}
        if intent.name == "LEARN_TEXTBOOK_UNIT":
            result = self.unit(intent.scope)
        elif intent.name == "START_PRACTICE":
            result = self.practice(intent.scope)
        elif INTENTS[intent.name]["route"] == "evidence":
            result = self.evidence(intent.scope, intent.name) | {"status": "EVIDENCE_READY"}
        else:
            result = self.language(intent)
        return {"ref": self.ref, "release": availability["release_version"], **result}

    def _text(self, paths):
        result = {}
        for relative in dict.fromkeys(paths):
            try:
                result[relative] = self.path(relative).read_text(encoding="utf-8")
            except (OSError, UnicodeError) as exc:
                raise ReadFailure(f"SOURCE_UNAVAILABLE: {relative}") from exc
        return result

    def _assets(self, relatives):
        for relative in relatives:
            self.path(relative)
        return list(dict.fromkeys(relatives))

    def unit(self, scope):
        key = scope.get("unit_key")
        if not isinstance(key, str):
            return {"status": "EXACT_UNIT_REQUIRED"}
        index = self.load("indexes/library_units.json")
        source = next((entry for entry in index["sources"] if key.startswith(entry + "-")), None)
        if source is None or ("source_id" in scope and scope["source_id"] != source):
            return {"status": "EXACT_UNIT_UNAVAILABLE"}
        lookup = index["sources"][source]
        line = lookup.get("line_by_unit_key", {}).get(key)
        if line is None and lookup.get("numeric_unit_number_is_line_number"):
            match = re.fullmatch(re.escape(source) + r"-U(\d{3})", key)
            line = int(match[1]) if match else None
        if not line or line > lookup["record_count"]:
            return {"status": "EXACT_UNIT_UNAVAILABLE", "path": lookup["file"]}
        with self.path(lookup["file"]).open(encoding="utf-8") as catalog:
            raw = next(islice(catalog, line - 1, line), None)
        if raw is None:
            return {"status": "EXACT_UNIT_UNAVAILABLE", "path": lookup["file"]}
        row = json.loads(raw)
        if row["unit_key"] != key or row["source_id"] != source or not row.get("material_file"):
            return {"status": "EXACT_UNIT_UNAVAILABLE", "path": lookup["file"]}
        if not self.private_projection:
            return {"status": "PRIVATE_PROJECTION_REQUIRED", "unit_key": key}
        payload = self.load(row["material_file"])
        if payload["unit_key"] != key:
            return {"status": "EXACT_UNIT_UNAVAILABLE", "path": row["material_file"]}
        return {"status": "TEACHING_READY", "unit_key": key, "path": row["material_file"],
                "title": row["title"], "theory": payload.get("theory"), "assets": self._assets(row.get("practice_assets", [])),
                "record_banks": list(row.get("record_files", {})), "limitations": row.get("limitations", []),
                "availability": row["availability"], "verification": row["academic_verification"],
                "publication_rights": row["publication_rights"], "stage": Stage.PREPARATION}

    def language(self, intent):
        scope = intent.scope
        bank = INTENTS[intent.name].get("bank")
        banks = (bank,) if bank else ("vocabulary", "collocations", "paraphrases", "grammar")
        topic = scope.get("topic_id")
        topics = self.load("curriculum/topics.json")
        if scope.get("unit_key") and not re.fullmatch(r"[A-Z0-9]+(?:-[A-Z0-9]+)+", scope["unit_key"]):
            return {"status": "EXACT_UNIT_UNAVAILABLE"}
        if (topic and topic not in topics) or (intent.name == "LEARN_TOPIC" and not topic):
            return {"status": "EXACT_TOPIC_REQUIRED"}
        sections = {}
        record_sources = {}
        expression = normalize(scope.get("expression", ""))
        for bank in banks:
            module = self.load(f"indexes/{bank}_index.json")["library"]
            if expression:
                directory = self.load(module["expression_directory"])
                pages = directory.get(f"{ord(expression[0]):04x}", [])
                page = next((page for page in pages if page["first"] <= expression <= page["last"]), None)
                matches = self.load(page["file"]).get(expression, []) if page else []
                if scope.get("unit_key"):
                    matches = [row for row in matches if row[0] == scope["unit_key"]]
                selections = [(module["record_path_pattern"].format(unit_key=unit), ids) for unit, ids in matches[:2]]
            elif scope.get("unit_key"):
                selections = [(module["record_path_pattern"].format(unit_key=scope["unit_key"]), [])]
            elif topic:
                units = self.load(module["topics_file"]).get(topic, [])
                selections = [(module["record_path_pattern"].format(unit_key=units[0]), [])] if units else []
            else:
                selections = [(module["default_record_file"], [])]
            records = []
            origins = []
            for relative, ids in selections:
                with self.path(relative).open(encoding="utf-8") as shard:
                    rows = map(json.loads, shard)
                    field = module["record_id_field"]
                    selected_ids = {scope["item_id"]} if scope.get("item_id") else set(ids)
                    if ids and selected_ids - set(ids):
                        continue
                    for row in islice((row for row in rows if not selected_ids or row[field] in selected_ids),
                                      max(0, 5 - len(records))):
                        records.append(row)
                        origins.append({"record_id": row[field], "path": relative, "ref": self.ref,
                                        "source_id": row.get("source_id"), "unit_key": row.get("unit_key")})
            if records:
                sections[bank] = records
                record_sources[bank] = origins
        return {"status": "TEACHING_READY" if sections else "EXACT_MATERIAL_UNAVAILABLE",
                "mode": "teaching", "topic_id": topic, "banks": sections, "record_sources": record_sources,
                "item_history_status": "UNKNOWN", "stage": Stage.PREPARATION}

    def practice(self, scope):
        skill = scope.get("skill")
        if skill not in {"reading", "listening", "writing", "speaking"}:
            return {"status": "EXACT_SKILL_REQUIRED"}
        index = self.load("indexes/skills_index.json")["skills"][skill]
        library = index["library"]
        fields = {"reading": {"volume", "test", "passage", "item_id", "item_ids", "item_numbers"},
                  "listening": {"volume", "test", "section", "item_id"},
                  "writing": {"part", "item_id", "source_id"},
                  "speaking": {"part", "item_id", "topic_id"}}
        if scope.keys() - (fields[skill] | {"skill"}):
            return {"status": "EXACT_SCOPE_UNAVAILABLE"}
        if skill in {"reading", "listening"}:
            if skill == "reading" and "item_id" in scope and not {"volume", "test", "passage"} & scope.keys():
                if scope["item_id"] == "PASSAGE-AUTH-RD01":
                    return self.authored_reading(index, scope)
                match = re.fullmatch(r"PASSAGE-(VOL[0-9]{2})-([0-9]{2})-RD([0-9]{2})", scope["item_id"])
                if match:
                    scope = scope | {"volume": match[1], "test": int(match[2]), "passage": int(match[3])}
            explicit = {key for key in ("volume", "test", "passage", "section", "item_id") if key in scope}
            if explicit and not {"volume", "test"} <= explicit:
                return {"status": "EXACT_VOLUME_AND_TEST_REQUIRED"}
            material = scope if explicit else library["default"]
            path = library["by_volume"].get(material["volume"])
            test = self.load(path).get(str(material["test"])) if path else None
            if test is None:
                return {"status": "EXACT_PRACTICE_UNAVAILABLE", "path": path}
            if skill == "reading":
                if "passage" not in material:
                    return {"status": "EXACT_PASSAGE_REQUIRED"}
                path = test["passages"].get(str(material["passage"]))
                if not path:
                    return {"status": "EXACT_PRACTICE_UNAVAILABLE"}
                row = self.load(path)
                item = row["passage_id"]
                if scope.get("item_id", item) != item:
                    return {"status": "EXACT_PRACTICE_UNAVAILABLE"}
                return self.reading(row, scope, library)
            if scope.get("item_id", test["test_id"]) != test["test_id"]:
                return {"status": "EXACT_PRACTICE_UNAVAILABLE"}
            return self.listening(test, scope)
        part = scope.get("part", library["default_part"])
        if part not in library["by_part"] or part == "part-2-pairing":
            return {"status": "EXACT_PRACTICE_UNAVAILABLE"}
        if "item_id" in scope and "part" not in scope:
            match = re.search(r"(TASK[12]|PART[123])", scope["item_id"])
            if not match:
                return {"status": "EXACT_PART_REQUIRED"}
            part = match[1][:-1].lower() + "-" + match[1][-1]
        rows = self.load(library["by_part"][part])
        item = scope.get("item_id")
        if "topic_id" in scope and item is None and skill == "speaking":
            choices = [key for key, row in rows.items()
                       if normalize(row["topic"]).replace(" ", "_") == scope["topic_id"]]
            if len(choices) != 1:
                return {"status": "EXACT_PRACTICE_UNAVAILABLE"}
            item = choices[0]
        if item is None:
            default = library.get("default_id") if skill == "writing" else library.get("default_part_2_id")
            item = default if default in rows else next(iter(rows), None)
        row = rows.get(item)
        if (not row or ("source_id" in scope and row.get("source_id") != scope["source_id"])
                or ("topic_id" in scope and normalize(row.get("topic", "")).replace(" ", "_") != scope["topic_id"])):
            return {"status": "EXACT_PRACTICE_UNAVAILABLE"}
        relative = row["prompt_file"]
        assets = self._assets(row.get("assets", []))
        return self.prepared(item, skill, [Slot(item)], self._text([relative]), assets,
                             row.get("limitations", []), library, task_evidence=True,
                             part=part, task_type=row.get("task_type"))

    def prepared(self, item, skill, slots, sources, assets, limits, library, **evidence):
        return {"status": "AWAITING_RESPONSE", "stage": Stage.AWAITING_RESPONSE,
                "exercise": Exercise(item, skill, tuple(slots), private_projection=self.private_projection, **evidence),
                "sources": sources, "assets": assets, "limitations": limits,
                "verification": library.get("academic_verification"), "publication_rights": library.get("publication_rights")}

    def reading(self, row, scope, library):
        item = row["passage_id"]
        if row["disposition"] != "PRACTICE_CANDIDATE":
            return {"status": "EXACT_PRACTICE_UNAVAILABLE", "source_id": item, "path": row["passage_file"]}
        requested = set(scope.get("item_ids", ()))
        numbers = set(scope.get("item_numbers", ()))
        found, slots, paths = set(), [], [row["passage_file"]]
        assets = list(row["assets"])
        for group in row["groups"]:
            questions = group["questions"]
            if requested or numbers:
                questions = [q for q in questions if (not requested or q["question_id"] in requested
                                                       or requested & set(q["slots"].values()))
                             and (not numbers or numbers & set(q["numbers"]))]
            if questions:
                paths.append(group["file"])
                assets += group["assets"]
            for question in questions:
                found.add(question["question_id"])
                found.update(question["slots"].values())
                for part, key in question["slots"].items():
                    numbers_in_question = question["numbers"]
                    number = numbers_in_question[0] if len(numbers_in_question) == 1 else question["blanks"].get(part)
                    if number is None and len(numbers_in_question) > 1:
                        prefix = question["question_id"].rsplit("-", 1)[0]
                        number = next((n for n in numbers_in_question if part == f"{prefix}-{n:03}"), None)
                    if type(number) is not int:
                        number = None
                    if (not requested or key in requested or question["question_id"] in requested) and (
                            not numbers or number in numbers):
                        slots.append(Slot(key, number=number, question=question["question_id"]))
                paths.append(question["file"])
                assets += question["assets"]
        if not slots or requested - found or numbers - {slot.number for slot in slots}:
            return {"status": "EXACT_ITEMS_UNAVAILABLE", "source_id": item}
        sources = self._text(paths)
        return self.prepared(item, "reading", slots, sources, self._assets(assets),
                             ["S04_QUALITATIVE_SELF_CHECK_ONLY"], library, task_evidence=True)

    def listening(self, test, scope):
        item = test["test_id"]
        if not test["learner_file"]:
            return {"status": "QUESTIONS_UNAVAILABLE", "source_id": item}
        sections = test["section_audio"]
        section = str(scope["section"]) if "section" in scope else None
        if section and section not in sections:
            return {"status": "EXACT_SECTION_UNAVAILABLE", "source_id": item}
        audio = [sections[section]] if section else list(sections.values())
        missing = [row.get("missing_audio_file") for row in audio
                   if row["status"] != "available" or not row.get("audio_file")]
        if missing:
            return {"status": "AUDIO_UNAVAILABLE", "source_id": item, "section": section,
                    "missing_audio": list(dict.fromkeys(missing)), "limitations": test["limitations"],
                    "mode": "strategy_only"}
        # shortcut: audio availability requires an adapter audition contract, enable after client proof.
        return {"status": "AUDIBLE_AUDIO_CAPABILITY_REQUIRED", "source_id": item, "section": section}

    def evidence(self, scope, intent_name):
        skill = scope.get("skill", "general")
        index = self.load("indexes/principles_index.json")
        skills = self.load("indexes/skills_index.json")["skills"]
        sources = index["principles"] | {row["id"]: row for row in index["supplementary_sources"]}
        ids = scope.get("principle_ids") or index["method_defaults"].get(skill, index["method_defaults"]["general"])
        if intent_name == "PLAN_STUDY":
            ids = ["GN-WF-001"]
        elif intent_name == "FLUENCY_ROUTINE":
            ids = ["SP-CORE-001", "SP-CORE-002"] if skill == "speaking" else ["GN-WF-001"]
        if any(key not in sources or sources[key]["skill"] not in {skill, "general"} for key in ids):
            raise ReadFailure("PRINCIPLE_SCOPE_UNAVAILABLE")
        paths = ["rules/evidence-first-feedback.md", *(sources[key]["path"] for key in ids)]
        if intent_name in {"PLAN_STUDY", "FLUENCY_ROUTINE"} and "GN-WF-001" in ids:
            paths.append("ROADMAP.md")
        relevant = skills.get(skill, {})
        if intent_name in {"ASSESS_RESPONSE", "SUBMIT_ANSWERS"} and skill in {"writing", "speaking"}:
            paths.append(relevant["rubric_file"])
            library = relevant["library"]
            if skill == "writing":
                selected = {
                    "task1_process_diagram": ("NB26-WR-T1-PROCESS-001", "STRAT-NB26-PROC-001"),
                    "task-2": ("NB26-WR-PROMPT-ANALYSIS-001", "STRAT-NB26-WR-001"),
                }.get(scope.get("part") if scope.get("part") == "task-2" else scope.get("task_type"), ())
                paths.extend(sources[key]["path"] for key in selected)
            elif scope.get("part") == "part-2":
                paths.extend(library.get("feedback_principles", []))
        return {"evidence": self._text(paths)}

    def feedback(self, turn, exercise=None, submission=None):
        if not isinstance(turn, LearnerTurn):
            return {"status": "RELEASE_AUTHORIZATION_REQUIRED", "stage": Stage.AWAITING_RESPONSE}
        if exercise is not None and exercise is not turn.exercise:
            return {"status": "SCOPE_MISMATCH", "stage": Stage.AWAITING_RESPONSE}
        try:
            return self._feedback(turn, submission)
        except Exception:  # noqa: BLE001 - file and adapter failures may contain protected data
            return {"status": "UNAVAILABLE", "reason": "FEEDBACK_UNAVAILABLE"}

    def _feedback(self, turn, submission):
        exercise = turn.exercise
        numbers = solution_request(turn.message)
        requested, observed = (), None
        if numbers is not None and exercise:
            if numbers:
                matched = [slot for slot in exercise.slots if slot.number in numbers]
                if len(matched) != len(set(numbers)) or {slot.number for slot in matched} != set(numbers):
                    return {"status": "SCOPE_MISMATCH", "stage": Stage.AWAITING_RESPONSE}
                requested = tuple(slot.id for slot in matched)
            else:
                requested = tuple(slot.id for slot in exercise.slots)
        elif (isinstance(submission, ObservedSubmission) and submission.turn is turn
              and isinstance(submission.response, Submission)):
            observed = submission.response
        result = transition(exercise, observed, requested=requested)
        if result["status"] != "ELIGIBLE":
            return result
        if exercise.skill == "vocabulary":
            # Slot identifiers and unscoped evidence can disclose recall targets.
            attempted = len(result["attempted"])
            return {
                "status": "FEEDBACK_READY" if attempted else "SCOPED_SOLUTIONS_UNAVAILABLE",
                "stage": Stage.FEEDBACK_RELEASED if attempted else result["stage"],
                "assessment_stage": result["stage"],
                "attempted_count": attempted,
                **{key: result[key] for key in ("observation", "grading", "unavailable_dimensions",
                                                "verified_accuracy", "official_band", "estimated_band")},
            }
        scope = {"skill": exercise.skill, "part": exercise.part, "task_type": exercise.task_type}
        result |= self.evidence(scope, "SUBMIT_ANSWERS" if observed else "REQUEST_SOLUTIONS")
        if exercise.skill == "reading" and self.private_projection and exercise.private_projection:
            if re.fullmatch(r"PASSAGE-VOL[0-9]{2}-[0-9]{2}-RD[0-9]{2}", exercise.source):
                paths, metadata = self._reading_key_paths(exercise, observed, requested)
                keys = []
                for slots, path, questions in paths:
                    key = self.load(path)
                    if key["question_id"] not in questions:
                        raise ReadFailure("FEEDBACK_SOURCE_MISMATCH")
                    keys.append({"slots": list(slots), "data": {
                        field: key[field] for field in ("target_value", "acceptable_alternates", "case_sensitive")
                    }})
                result |= metadata
                if keys:
                    result["reference_keys"] = keys
            if exercise.source == "PASSAGE-AUTH-RD01":
                item, eligible = self._authored_key_scope(result["solution_scope"])
                if not eligible:
                    result["key_limitation"] = "FULL_SCOPE_REQUIRED_FOR_COMBINED_KEY"
                else:
                    try:
                        payload = self.load(item["answer_key_file"])
                    except ReadFailure:
                        result["key_limitation"] = f"SOURCE_UNAVAILABLE: {item['answer_key_file']}"
                    else:
                        if (payload["passage_id"] != item["passage_id"]
                                or payload["question_set_id"] != "QSET-AUTH-RD01"
                                or payload["answers"].keys() != eligible):
                            raise ReadFailure("FEEDBACK_SOURCE_MISMATCH")
                        result["reference_keys"] = [{"slots": [key], "data": payload["answers"][key]}
                                                    for key in result["solution_scope"]]
                        result["key_label"] = item["key_label_vi"]
        if result["attempted"] or result.get("reference_keys"):
            result |= {"assessment_stage": result["stage"], "stage": Stage.FEEDBACK_RELEASED, "status": "FEEDBACK_READY"}
        else:
            result["status"] = "SCOPED_SOLUTIONS_UNAVAILABLE"
        return result

    def _reading_key_paths(self, exercise, submission, requested):
        relative = f"indexes/reading/feedback/{exercise.source}.json"
        try:
            index = self.load(relative)
        except ReadFailure:
            return [], {"key_limitation": f"SOURCE_UNAVAILABLE: {relative}"}
        if index["passage_id"] != exercise.source:
            raise ReadFailure("FEEDBACK_SOURCE_MISMATCH")
        paired = index["paired_keys"]
        decision = transition(exercise, submission, requested=requested, pairs=[row["slots"] for row in paired])
        eligible = set(decision["solution_scope"])
        mapping = {slot.id: slot.question for slot in exercise.slots}
        paths = [((slot,), path, {mapping[slot]}) for slot, path in index["keys_by_slot"].items() if slot in eligible]
        paths.extend((tuple(sorted(pair["slots"])), pair["file"], {mapping[slot] for slot in pair["slots"]})
                     for pair in paired if len(set(pair["slots"])) > 1 and set(pair["slots"]) <= eligible)
        return paths, {"key_label": index["label_vi"], "solution_scope": sorted(eligible)}

    def authored_reading(self, index, scope):
        row = next(row for row in index["items"] if row["passage_id"] == "PASSAGE-AUTH-RD01")
        questions = self.load(row["question_file"])
        selected = self.authored_questions(questions, scope)
        if not selected:
            return {"status": "EXACT_ITEMS_UNAVAILABLE", "source_id": row["passage_id"]}
        result = self.prepared(row["passage_id"], "reading", [Slot(key, number=number) for key, number, _ in selected],
                               self._text([row["passage_file"]]), [], [row["grading_scope"]], row, task_evidence=True)
        result["questions"] = [question for _, _, question in selected]
        return result

    def authored_questions(self, payload, scope):
        if payload["passage_id"] != "PASSAGE-AUTH-RD01":
            raise ReadFailure("PRACTICE_SOURCE_MISMATCH")
        ids = set(scope.get("item_ids", ()))
        numbers = set(scope.get("item_numbers", ()))
        selected = []
        for group in payload["groups"]:
            for question in group["questions"]:
                key, number = question["question_id"], question["number"]
                if (not ids or key in ids) and (not numbers or number in numbers):
                    selected.append((key, number, {"prompt": question["prompt"], "instructions": group["instructions"],
                                                   "number": number, "question_type": group["question_type"]}))
        if ids - {key for key, _, _ in selected} or numbers - {number for _, number, _ in selected}:
            return []
        return selected

    def _authored_key_scope(self, requested):
        index = self.load("indexes/skills_index.json")["skills"]["reading"]
        item = next(row for row in index["items"] if row["passage_id"] == "PASSAGE-AUTH-RD01")
        questions = self.load(item["question_file"])
        eligible = {key for key, _, _ in self.authored_questions(questions, {})}
        # shortcut: open the combined file only for full scope, use partial keys when separately addressable.
        return item, eligible if eligible == set(requested) else set()
