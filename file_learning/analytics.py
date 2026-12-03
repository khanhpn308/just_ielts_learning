"""Exact assessment statistics and learner-local period aggregation."""

from collections import Counter, defaultdict
from datetime import date, timedelta

LEXICAL_OUTCOMES = ("recalled", "productive", "assisted", "failed")


def period_bounds(as_of, period, *, start=None, end=None):
    """Dates are inclusive at start and exclusive at end."""
    day = date.fromisoformat(as_of)
    if period == "all":
        return None, None
    if period == "custom":
        if start is None or end is None or date.fromisoformat(start) >= date.fromisoformat(end):
            raise ValueError("INVALID_PERIOD")
        return start, end
    if period == "daily":
        first, after = day, day + timedelta(days=1)
    elif period == "weekly":
        first = day - timedelta(days=day.weekday())
        after = first + timedelta(days=7)
    elif period == "monthly":
        first = day.replace(day=1)
        after = (first + timedelta(days=32)).replace(day=1)
    elif period == "yearly":
        first, after = date(day.year, 1, 1), date(day.year + 1, 1, 1)
    else:
        raise ValueError("INVALID_PERIOD")
    return first.isoformat(), after.isoformat()


def _ratio(numerator, denominator):
    return {"numerator": numerator, "denominator": denominator,
            "rate": numerator / denominator if denominator else None}


def lexical_rates(outcomes):
    denominator = sum(outcomes.get(key, 0) for key in LEXICAL_OUTCOMES)
    return {
        "independent_recall": _ratio(outcomes.get("recalled", 0) + outcomes.get("productive", 0), denominator),
        "assisted": _ratio(outcomes.get("assisted", 0), denominator),
        "failed": _ratio(outcomes.get("failed", 0), denominator),
    }


def fact(row, before, after):
    """Project one analytics fact during replay. Omit answer text and corrections."""
    kind = row["kind"]
    if kind == "decay":
        return {"date": row["effective_date"], "kind": kind, "domain": row["domain"],
                "knowledge_id": row["knowledge_id"], "session_id": None}
    item = row["payload"]
    result = {
        "date": row["local_date"], "kind": kind, "session_id": row["session_id"],
        "topics": item.get("topics", (after or {}).get("topics", [])),
        "first_assessment": bool(
            after and after.get("metric_assessed") and not (before or {}).get("metric_assessed")
        ),
        "first_item_day": bool(after and after.get("days", {}).get(row["local_date"], {}).get("metric_assessed")
                               and not (before or {}).get("days", {}).get(row["local_date"], {}).get("metric_assessed")),
        "first_learned": bool(after and after.get("ever_learned") and not (before or {}).get("ever_learned")),
    }
    if after:
        result.update(domain=after["domain"], knowledge_id=after["knowledge_id"],
                      knowledge_kind=after.get("knowledge_kind"), skills=after.get("skills", []))
    if kind == "introduction":
        result["first_introduction"] = before is None or "introduced_date" not in before
        result["eligibility"] = item["eligibility"]
    elif kind in ("lexical_assessment", "grammar_assessment", "error_assessment"):
        result["outcome"] = item["outcome"]
    elif kind == "error_occurrence":
        result.update(skill=item["skill"], classification=item["classification"],
                      recurrence=after["recurrence_count"] - (before or {}).get("recurrence_count", 0))
    elif kind == "practice_attempt":
        result.update(skill=item["skill"], score=item["score"], task_id=item["task_id"],
                      modality=item["modality"], limitations=item["limitations"], sources=row["source_refs"],
                      observation_id=row["observation_id"], rubric_ref=item["rubric_ref"])
    elif kind == "session":
        result.update(duration_minutes=item["duration_minutes"],
                      duration_provenance=item["duration_provenance"], skills=item["skills"])
    elif kind == "curriculum":
        result.update(track_id=item["track_id"], unit_id=item["unit_id"], status=item["status"])
    return result


def _empty_bucket():
    return {
        "counts": {}, "outcomes": {}, "introduced": [], "assessed": [], "reviewed_days": [],
        "learned_vocabulary": [], "assessment_lapses": [], "decay_lapses": [],
        "sessions": [], "durations": {}, "scores": [], "curriculum": {},
        "weakness": {},
    }


def partition(facts, *, skill=None, topic=None, knowledge_kind=None):
    """Build bounded daily inputs. Changed dates can be independently replaced."""
    days = defaultdict(_empty_bucket)
    for row in facts:
        if skill and skill not in {row.get("skill"), *row.get("skills", [])}:
            continue
        if topic and topic not in row.get("topics", []):
            continue
        if knowledge_kind and row.get("knowledge_kind") != knowledge_kind:
            continue
        bucket = days[row["date"]]
        kind = row["kind"]
        counts = bucket["counts"]
        counts[kind] = counts.get(kind, 0) + 1
        item = [row.get("domain"), row.get("knowledge_id")]
        if row["session_id"] is not None:
            bucket["sessions"].append(row["session_id"])
        if kind == "introduction" and row["first_introduction"]:
            bucket["introduced"].append(item)
            subtype = f'introduced_{row["knowledge_kind"] or row["domain"]}'
            counts[subtype] = counts.get(subtype, 0) + 1
        elif kind in ("lexical_assessment", "grammar_assessment", "error_assessment"):
            outcome = row["outcome"]
            if outcome in ("guided_application", "guided_repair"):
                continue
            domain = item[0]
            outcomes = bucket["outcomes"].setdefault(domain, {})
            outcomes[outcome] = outcomes.get(outcome, 0) + 1
            bucket["assessed"].append(item)
            bucket["reviewed_days"].append([*item, row["date"]])
            if row.get("first_learned"):
                bucket["learned_vocabulary"].append(item)
            if outcome == "failed":
                bucket["assessment_lapses"].append(item)
        elif kind == "decay":
            bucket["decay_lapses"].append(item)
        elif kind == "error_occurrence":
            counts["recurrence"] = counts.get("recurrence", 0) + row["recurrence"]
            label = f'{row["skill"]}/{row["classification"]}'
            bucket["weakness"][label] = bucket["weakness"].get(label, 0) + 1
        elif kind == "session" and row["duration_minutes"] is not None:
            session = row["session_id"]
            if session in bucket["durations"]:
                raise ValueError("DUPLICATE_SESSION_DURATION")
            bucket["durations"][session] = row["duration_minutes"]
        elif kind == "practice_attempt" and row["score"] is not None:
            bucket["scores"].append({key: row[key] for key in (
                "skill", "task_id", "score", "date", "modality", "limitations", "sources",
                "observation_id", "rubric_ref",
            )})
        elif kind == "curriculum":
            bucket["curriculum"][f'{row["track_id"]}/{row["unit_id"]}'] = row["status"]
    return dict(days)


def aggregate(days, *, bounds=(None, None), coverage="complete", include_scores=True):
    start, end = bounds
    selected = [bucket for day, bucket in sorted(days.items())
                if (start is None or day >= start) and (end is None or day < end)]
    counts, outcomes, weakness = Counter(), defaultdict(Counter), Counter()
    members = defaultdict(set)
    durations, scores, curriculum = {}, [], {}
    for bucket in selected:
        counts.update(bucket["counts"])
        weakness.update(bucket["weakness"])
        for domain, outcome in bucket["outcomes"].items():
            outcomes[domain].update(outcome)
        for field in ("introduced", "assessed", "learned_vocabulary", "reviewed_days",
                      "assessment_lapses", "decay_lapses"):
            members[field].update(map(tuple, bucket[field]))
        members["sessions"].update(bucket["sessions"])
        if durations.keys() & bucket["durations"].keys():
            raise ValueError("DUPLICATE_SESSION_DURATION")
        durations.update(bucket["durations"])
        if include_scores:
            scores.extend(bucket["scores"])
        curriculum.update(bucket["curriculum"])
    lapse_total = counts["decay"] + sum(domain.get("failed", 0) for domain in outcomes.values())
    rates = lexical_rates(outcomes["lexical"])
    return {
        "coverage": coverage, "start": start, "end_exclusive": end, "counts": dict(counts),
        "outcomes": {domain: dict(values) for domain, values in outcomes.items()},
        "introduced_unique": len(members["introduced"]), "assessed_unique": len(members["assessed"]),
        "reviewed_item_days": len(members["reviewed_days"]),
        "learned_vocabulary_unique": len(members["learned_vocabulary"]),
        "lexical_rates": rates,
        "grammar_independent_use": _ratio(outcomes["grammar"]["independent_use"], sum(outcomes["grammar"].values())),
        "error_independent_success": _ratio(outcomes["error"]["independent_correct"], sum(outcomes["error"].values())),
        "assessment_lapses": lapse_total - counts["decay"], "decay_lapses": counts["decay"],
        "lapses": lapse_total, "lapse_items": len(members["assessment_lapses"] | members["decay_lapses"]),
        "sessions": len(members["sessions"]),
        "study_duration_minutes": sum(durations.values()) if durations else None,
        "sessions_with_duration": len(durations),
        "curriculum_statuses": dict(Counter(curriculum.values())),
        "weakness_errors": dict(weakness), "scores": scores,
    }


def current(states, *, as_of, maintenance_coverage=None, coverage="complete"):
    domains = defaultdict(Counter)
    for state in states.values():
        domain = domains[state["domain"]]
        level = state["status"] if state["domain"] == "error" else state["level"]
        domain[f"level_{level}"] += 1
        domain[f'stage_{state["stage"]}'] += 1
        domain["long_term"] += bool(state["phase"])
        domain["verification"] += bool(state["verification"] or (
            state["domain"] == "error" and state["due"] and state["due"] < as_of
        ))
        due = state["due"]
        if due is None:
            domain["unscheduled"] += 1
        elif state["defer_until"] and state["defer_until"] > as_of:
            domain["deferred"] += 1
        elif due <= as_of:
            domain["due"] += 1
            domain["overdue"] += due < as_of
    return {"as_of": as_of, "maintenance_coverage": maintenance_coverage, "coverage": coverage,
            "domains": {key: dict(value) for key, value in domains.items()}}



def merge_save(history, facts, states):
    """Advance the exact all-time overview from one new, previously unseen session."""
    change = aggregate(partition(facts), include_scores=False)
    for field in ("counts", "weakness_errors"):
        combined = Counter(history[field])
        combined.update(change[field])
        history[field] = dict(combined)
    for domain, outcomes in change["outcomes"].items():
        history["outcomes"][domain] = dict(Counter(history["outcomes"].get(domain, {})) + Counter(outcomes))
    history["lexical_rates"] = lexical_rates(history["outcomes"].get("lexical", {}))
    for domain, label, outcome in (
        ("grammar", "grammar_independent_use", "independent_use"),
        ("error", "error_independent_success", "independent_correct"),
    ):
        results = history["outcomes"].get(domain, {})
        history[label] = _ratio(results.get(outcome, 0), sum(results.values()))
    for name in ("introduced_unique", "learned_vocabulary_unique", "assessment_lapses", "lapses",
                 "sessions", "sessions_with_duration"):
        history[name] += change[name]
    history["assessed_unique"] += sum(row["first_assessment"] for row in facts)
    history["reviewed_item_days"] += sum(row["first_item_day"] for row in facts)
    history["lapse_items"] += sum(
        (before or {}).get("lapse_count", 0) == 0 and bool(after["lapse_count"])
        for before, after in states.values()
    )
    minutes = change["study_duration_minutes"]
    if minutes is not None:
        history["study_duration_minutes"] = (history["study_duration_minutes"] or 0) + minutes
    return history
