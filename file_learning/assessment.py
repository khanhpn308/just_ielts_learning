"""Assessment scope and new-score provenance checks (no state migration)."""
import re
from pathlib import Path

from file_learning.records import parse_object

ROOT = Path(__file__).resolve().parents[1]
ASSESSMENT_CATALOG = parse_object((ROOT / "agent-runtime/assessment.json").read_bytes(), max_bytes=128 * 1024)
LISTENING = "library/private/staging/normalized/listening_materials/"


def binding(skill, task):
    if skill == "reading":
        entry = ASSESSMENT_CATALOG.get(task)
        if not isinstance(entry, dict):
            return None
        prompt_path, key_path = entry.get("prompt_path"), entry.get("path")
        if isinstance(prompt_path, str) and isinstance(key_path, str):
            return prompt_path, key_path
        return None
    if skill == "listening" and isinstance(task, str) and re.fullmatch(r"TEST-IELTS-VOL[0-9]{2}-[0-9]{2}-LIS", task):
        return (f"{LISTENING}learner_tests/{task}.json",
                f"{LISTENING}answer_keys/{task}_key.json")
    return None


def matched_scope(skill, task, prompt, submitted):
    """Read only a pinned prompt; submitted IDs cannot define the eligible universe."""
    try:
        if skill == "reading":
            if prompt["skill"] != "reading" or prompt["question_set_id"] != task:
                return False
            questions = [q for group in prompt["groups"] for q in group["questions"]]
        elif skill == "listening":
            if prompt["test_id"] != task or prompt["material_role"] != "learner_test_only":
                return False
            questions = [q for sec in prompt["sections"] for q in sec["questions"]]
        else:
            return False
        ids = [q["question_id"] for q in questions]
        return bool(ids) and len(ids) == len(set(ids)) == len(submitted) and set(ids) == set(submitted)
    except (KeyError, TypeError, ValueError):
        return False


def prompt_bound(skill, task, ref):
    paths = binding(skill, task)
    return bool(paths and isinstance(ref, dict) and ref.get("path") == paths[0]
                and ref.get("source_id") == task
                and isinstance(ref.get("commit"), str) and re.fullmatch(r"[0-9a-f]{40}", ref["commit"])
                and isinstance(ref.get("repository"), str) and re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", ref["repository"]))


def key_route(skill, task, ref, submitted, read_prompt):
    if not prompt_bound(skill, task, ref) or read_prompt is None:
        return None
    try:
        prompt = read_prompt(ref)
        if matched_scope(skill, task, prompt, submitted):
            return binding(skill, task)[1]
    except (ValueError, KeyError, TypeError, OSError):
        pass
    return None


def validate_new_practice(row, read_source):
    """Validate new saves only; historical ledger and receipt replay remain immutable."""
    p = row["payload"]
    score = p["score"]
    if score is None:
        return
    skill, task, rubric = p["skill"], p["task_id"], p["rubric_ref"]

    def need(ok):
        if not ok:
            raise ValueError("UNVERIFIED_SCORE_EVIDENCE")

    if score["type"] == "official":
        # Supplied official_result is separate evidence, not authenticated by the worker.
        return
    if score["type"] == "model_estimated":
        # Installed Writing/Speaking rubrics are qualitative checklists, not band descriptors.
        raise ValueError("UNVERIFIED_SCORE_EVIDENCE")
    if skill == "reading":
        entry = ASSESSMENT_CATALOG.get(task)
        need(entry is not None and entry.get("grading_scope") == "OBJECTIVE_PRACTICE_ALLOWED"
             and entry.get("objective_score_allowed") is True)
    paths = binding(skill, task)
    need(paths and rubric and rubric["path"] == paths[1] and rubric["source_id"] == task)
    prompts = [s for s in row["source_refs"] if prompt_bound(skill, task, s)
               and s["repository"] == rubric["repository"] and s["commit"] == rubric["commit"]]
    need(len(prompts) == 1)
    prompt = read_source(prompts[0])
    need(matched_scope(skill, task, prompt, p["submitted_scope"]))
    if skill == "listening":
        need(p["modality"] in ("audio", "mixed") and not p["limitations"])
    # Only inspect a key after scope and immutable prompt binding have succeeded.
    key = read_source(rubric)
    scope = p["submitted_scope"]
    if skill == "reading":
        need(key.get("question_set_id") == task and key.get("passage_id") == prompt.get("passage_id")
             and key.get("verification_status") == "verified"
             and key.get("official_answer_authority") is True)
        answers = key.get("answers", {})
        need(isinstance(answers, dict) and set(answers) == set(scope))
        items = answers
    else:
        need(key.get("test_id") == task and key.get("material_role") == "answer_key_and_evidence")
        entries = key.get("items", [])
        need(isinstance(entries, list) and len(entries) == len(scope) and all(isinstance(x, dict) for x in entries))
        items = {x.get("question_id"): x for x in entries}
        need(set(items) == set(scope) and all(x.get("answer_provenance_status") == "verified"
             and x.get("source_key_ref") and x.get("validation_flags") == [] for x in entries))
    # Reproduce the raw score from the complete submitted map; never infer a band.
    try:
        from file_learning.records import parse_object
        submission = parse_object(p["evidence"].encode(), max_bytes=16384)
        need(set(submission) == set(scope) and all(isinstance(v, str) and v.strip() for v in submission.values()))

        def norm(v):
            return " ".join(v.casefold().split())

        count = 0
        for q in scope:
            item = items[q]
            target = item["target_value"]
            alternatives = item.get("acceptable_alternates", [])
            need(isinstance(target, str) and isinstance(alternatives, list)
                 and all(isinstance(v, str) for v in alternatives))
            count += norm(submission[q]) in {norm(v) for v in [target, *alternatives]}
        need(score["maximum"] == len(scope) and score["value"] == count)
    except (KeyError, TypeError, AttributeError):
        raise ValueError("UNVERIFIED_SCORE_EVIDENCE") from None
