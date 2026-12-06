"""Read-only advisory workload reference; no learner records or policy changes."""
from math import isfinite


def minutes(value):
    if value is not None and (type(value) not in (int, float) or not isfinite(value) or value < 0):
        raise ValueError("INVALID_MINUTES")
    return value


def count(value):
    if type(value) is not int or value < 0:
        raise ValueError("INVALID_COUNT")
    return value


def workload(*, available_minutes, review_minutes=None, due_remaining=None,
             complete=False, recent_recall=None, recall_target=None,
             candidates=(), choice=None, new_minutes=None):
    """Candidates are ordered curriculum items (id, kind, estimated minutes).
    Targets/estimates are explicit inputs, not hidden thresholds or quotas.
    None means unavailable. No save, defer, mastery or default mutation.
    """
    available = minutes(available_minutes)
    estimate = minutes(review_minutes)
    if available is None or available <= 0:
        raise ValueError("SESSION_TIME_REQUIRED")
    if due_remaining is not None:
        count(due_remaining)
    if choice not in (None, "new", "early_review", "due"):
        raise ValueError("INVALID_CHOICE")
    high = (estimate > available if complete and due_remaining is not None and estimate is not None
            else None)
    if complete and due_remaining == 0:
        high = False
    recall = None
    if recent_recall is not None:
        correct, total = recent_recall
        count(correct); count(total)
        if correct > total:
            raise ValueError("INVALID_RECALL")
        if total:
            recall = correct / total
    if recall_target is not None and (type(recall_target) not in (int, float)
            or not isfinite(recall_target) or not 0 <= recall_target <= 1):
        raise ValueError("INVALID_RECALL_TARGET")
    low = recall < recall_target if recall is not None and recall_target is not None else None
    short = 10 <= available <= 15
    reasons = [name for flag, name in ((high,"HIGH_BACKLOG"), (low,"LOW_INDEPENDENT_RECALL"),
                                      (short,"SHORT_SESSION")) if flag]
    due_done = complete and due_remaining == 0
    recommendation = ("FOCUS_DUE_AND_WEAKNESSES" if high or low or (short and due_remaining is not None and due_remaining > 0)
                      else "CHOOSE_NEW_OR_EARLY" if due_done else "FOLLOW_CURRICULUM")
    result = {"recommendation":recommendation,"reasons":reasons,"high_backlog":high,
              "low_recall":low,"independent_recall":recall,"due_complete":due_done,
              "learner_choice":choice,"choices":("new","early_review") if due_done else ("due","new"),
              "new_items":None,"counts":None,"priority":"ranked_due_first" if not due_done else "curriculum",
              "writes":False}
    # Never automatically start new study or early review when choice is required.
    if choice is None or choice != "new":
        return result
    if new_minutes is not None:
        budget = minutes(new_minutes)
        if budget > available:
            raise ValueError("NEW_TIME_EXCEEDS_SESSION")
    elif due_done:
        budget = available
    elif complete and estimate is not None:
        budget = max(0, available - estimate)
    else:
        return result  # no invented time allocation
    # A requested allocation can override the recommendation, not postpone due dates.
    selected, seen = [], set()
    counts = {"vocabulary":0,"collocation":0}
    for identifier, kind, cost in candidates:
        if not isinstance(identifier,str) or not identifier or identifier in seen or kind not in counts:
            raise ValueError("INVALID_CURRICULUM_ITEM")
        seen.add(identifier)
        cost = minutes(cost)
        if cost is None or cost == 0:
            raise ValueError("ITEM_ESTIMATE_REQUIRED")
        if cost > budget:
            break  # preserve curriculum order
        budget -= cost
        selected.append(identifier)
        counts[kind] += 1
    return result | {"new_items":selected,"counts":counts,"unused_new_minutes":budget}


class ReviewRound:
    """Technical pagination only; one pinned global due stream, no pedagogical cap."""
    def __init__(self, reader, as_of, *, session_id, page_size=20, coverage="complete"):
        self.reader, self.as_of, self.page_size = reader, as_of, page_size
        self.coverage = coverage
        self.session_id = session_id
        self.observation_ids = set()
        self.cursor, self.total = None, None
        self.seen, self.completed = set(), set()
        self.exhausted = False
        self.complete = coverage == "complete"

    def next_page(self):
        if self.exhausted:
            return ()
        page = self.reader.ranked(self.as_of, limit=self.page_size, cursor=self.cursor)
        if page["commit"] != self.reader.commit or (self.total is not None and page["total"] != self.total):
            raise ValueError("REVIEW_SNAPSHOT_CHANGED")
        self.total = count(page["total"])
        self.complete = self.complete and page["complete"] is True
        ids = [(row["domain"],row["id"]) for row in page["items"]]
        if len(ids) != len(set(ids)) or self.seen.intersection(ids):
            raise ValueError("DUPLICATE_REVIEW_ITEM")
        self.seen.update(ids)
        self.cursor = page["cursor"]
        self.exhausted = self.cursor is None
        if len(self.seen)>self.total or (self.exhausted and len(self.seen)!=self.total):
            raise ValueError("REVIEW_COVERAGE_MISMATCH")
        return tuple(ids)  # no recall targets or corrections

    def observed_completion(self, key, observation):
        # The ingress adapter attests actual learner evidence; check its record and binding.
        from file_learning.records import validate_observation
        from file_learning.ledger import identity
        if key not in self.seen:
            raise ValueError("UNSEEN_REVIEW_ITEM")
        validate_observation(observation)
        if (observation["kind"] not in ("lexical_assessment","grammar_assessment","error_assessment")
                or observation["evidence_status"] != "observed"
                or observation["session_id"] != self.session_id
                or observation["local_date"] != self.as_of
                or identity(observation) != key):
            raise ValueError("REVIEW_EVIDENCE_MISMATCH")
        oid = observation["observation_id"]
        if oid in self.observation_ids:
            raise ValueError("DUPLICATE_REVIEW_OBSERVATION")
        self.observation_ids.add(oid)
        self.completed.add(key)

    def remaining(self):
        return None if self.total is None or not self.complete else self.total-len(self.completed)


def retest(history, *, context_id, forms=("meaning_recall","form_recall","production")):
    """History is actual ordered (outcome, form, context_id) for one target.
    Repeated failure means consecutive independent failures (at least two).
    No synthetic assessment or correction is generated.
    """
    if len(history)<2 or any(r[0]!="failed" for r in history[-2:]):
        return None
    if not context_id or context_id in {r[2] for r in history}:
        raise ValueError("NOVEL_CONTEXT_REQUIRED")
    previous = history[-1][1]
    form = next((f for f in forms if f!=previous),None)
    if form is None:
        raise ValueError("ALTERNATIVE_FORM_REQUIRED")
    return {"form":form,"context_id":context_id,"contrast":True,"diagnose":True,"assessment":None}


def persisted_default_minutes(profile):
    """Read optional persisted default session minutes from pinned profile.json."""
    value = (profile or {}).get("default_session_minutes")
    if value is None:
        return None
    if type(value) is not int or not 1 <= value <= 480:
        raise ValueError("INVALID_WORKLOAD_DEFAULT")
    return value


def session_workload(default_minutes, *, requested_minutes=None, change_default=False,
                     installation_id=None, base_revision=None):
    default = minutes(default_minutes)
    requested = minutes(requested_minutes)
    if default == 0 or requested == 0 or (change_default and requested is None):
        raise ValueError("INVALID_WORKLOAD_CHANGE")
    authorized_request = None
    if change_default and installation_id is not None and base_revision is not None:
        if type(requested) is not int or not 1 <= requested <= 480:
            raise ValueError("INVALID_WORKLOAD_DEFAULT")
        if type(base_revision) is not int or base_revision < 0:
            raise ValueError("INVALID_WORKLOAD_REQUEST")
        from file_learning.records import digest
        payload = {"installation_id": installation_id, "base_revision": base_revision,
                   "default_session_minutes": requested}
        authorized_request = {"operation": "set_workload_default", "payload": payload,
                              "approved_digest": digest(payload)}
    return {"session_minutes": requested if requested is not None else default,
            "default_minutes": default,
            "proposed_default_minutes": requested if change_default else None,
            "authorized_request": authorized_request,
            "persisted": False}


def unmet_goal(planned, completed):
    """Summarize actual session evidence for the normal approved checkpoint."""
    count(planned); count(completed)
    return {"planned":planned,"completed":completed,"unmet":max(0,planned-completed),
            "carry_forward_quota":0,"saved":False,
            "checkpoint_note":f"Goal: {planned}; completed: {completed}; unmet: {max(0,planned-completed)}; no quota carry-over."}


def tutor_read_plan(intent, *, active_session=False, personalized=False, tracked=True):
    """Compose existing routes; no additional detailed SRS reads for curriculum-only study."""
    from file_learning.routing import plan
    route=plan([intent],active_session=active_session,tracked=tracked)
    return {"route":route,"read_ranked":bool(personalized or intent in
            ("REVIEW_DUE","REVIEW_ERRORS","REVIEW_TOPIC")),"writes":False}
