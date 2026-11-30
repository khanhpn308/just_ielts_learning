"""Private local submission workflow, called only by the authenticated learner channel."""
from consent import SaveIngress, scope_for
from evidence import Rejected
from feedback import normalize
from ingress import MAX_ACTIONS, canonical_uuid

COMMITTED = {"COMMITTED", "ALREADY_COMMITTED"}
OBSERVED_KINDS = {"submit", "introduce", "encounter", "activity"}
PRESENTATION_KINDS = {"begin_reading", "begin_recall", "hinted_recall", "present"}
FENCED_KINDS = PRESENTATION_KINDS | OBSERVED_KINDS
CLOCK_FIELDS = ("observed_at", "local_date", "timezone", "utc_offset_seconds")
REJECTED_STATUSES = {"DENIED", "NOT_SAVED", "REJECTED"}


class Submission:
    def __init__(self, installation, resource, client, bearer, request):
        self.identity = (installation, resource, client, bearer)
        self.request = request

    def call(self, operation, body):
        return self.request(scope_for(*self.identity), operation, body)

    def read(self, reference):
        try:
            return self.call("read", reference)
        except (OSError, ValueError):
            return {"status": "PENDING", "code": "READBACK_UNAVAILABLE", "session_id": reference["session_id"]}

    def resume(self, reference):
        """Use the registered exact suffix and verify each chunk across separate requests."""
        state = self.read(reference)
        for _ in range(130):
            if state.get("code") != "NEXT_CHUNK_REQUIRED":
                break
            index = state["committed_chunks"]
            try:
                result = self.call("execute", reference | {"chunk": index, "chunk_digest": state["next_chunk_digest"]})
            except (OSError, ValueError):
                state = self.read(reference)
                if state.get("committed_chunks", 0) <= index:
                    return state | {"code": "VERIFY_BEFORE_RETRY"}
                break
            if result.get("status") not in COMMITTED:
                if result.get("code") == "BATCH_ROLLED_BACK":
                    return state | {**result, "next_chunk_digest": None}
                return self.read(reference)
            state = self.read(reference)
            if state.get("receipts", [])[index:index + 1] != [result.get("receipts")]:
                return state | {"status": "PENDING", "code": "RECEIPT_READBACK_UNAVAILABLE"}
        return state

    def recover_closed(self, session):
        try:
            plans = self.call("list", {"session_id": session})
        except (OSError, ValueError):
            plans = {}
        for plan in plans.get("manifests", ()):
            if plan["mode"] == "session_end":
                state = self.read({"session_id": session, "manifest_id": plan["manifest_id"],
                                   "manifest_digest": plan["manifest_digest"]})
                if state.get("status") == "CLOSED_VERIFIED":
                    return state
        return {"status": "PENDING", "code": "CLOSURE_UNVERIFIED", "session_id": session}

    def stop(self, session, action_id):
        try:
            stopped = self.call("stop", {"session_id": session, "action_id": action_id})
        except (OSError, ValueError):
            return {"status": "PENDING", "code": "STOP_READBACK_UNAVAILABLE", "session_id": session}
        if stopped.get("status") != "ENDED_WITHOUT_SAVE":
            return stopped
        recovered = [
            self.read({"session_id": session, "manifest_id": plan["manifest_id"],
                       "manifest_digest": plan["manifest_digest"]})
            for plan in stopped["manifests"]
        ]
        if stopped["incomplete"] or any("receipts" not in plan for plan in recovered):
            return stopped | {"status": "PENDING", "code": "STOP_RECEIPT_RECONCILIATION_REQUIRED"}
        return stopped | {"prior_submissions": [
            {key: plan[key] for key in ("mode", "status", "code", "committed_chunks", "total_chunks")}
            | {"manifest_id": summary["manifest_id"]}
            for summary, plan in zip(stopped["manifests"], recovered, strict=True)
        ]}


class DurableIngress(SaveIngress):
    def __init__(self, *args, submission, request, **kwargs):
        self.submission = submission

        def prepare_or_authorize(scope, operation, body):
            if operation == "issue":
                return submission.call("authorize", body)
            if operation == "snapshot":
                return submission.call("snapshot", body)
            return request(scope, operation, body)

        super().__init__(*args, request=prepare_or_authorize, **kwargs)
        self._capture_retries = {}

    def learner_action(self, action_id, kind, **kwargs):
        with self._lock:
            if action_id in self._capture_retries and kind not in OBSERVED_KINDS:
                self._live()
                raise Rejected("OBSERVATION_ALREADY_BOUND", "RECONCILE")
            if kind not in FENCED_KINDS:
                return super().learner_action(action_id, kind, **kwargs)
            replay = action_id in self._actions
            retry = None if replay else self._capture_retries.get(action_id)
            if not replay and retry is None and len(self._actions) + len(self._capture_retries) >= MAX_ACTIONS:
                self._live()
                raise Rejected("EVIDENCE_UNAVAILABLE", "PENDING")
            if not replay:
                self._live()
                canonical_uuid(action_id)
                if self._stopped:
                    raise Rejected("INTERACTION_ENDED")
                if self._pending_stop:
                    return {"status": "END_WITHOUT_SAVE_PENDING"}
                if not self._opened:
                    raise Rejected("AUTH_CONTEXT_REQUIRED")
                if retry is None:
                    self._check_activity_preconditions(kind, kwargs)
                    blocked = self._coordinate_activity(action_id, kind)
                    if blocked is not None:
                        return blocked
            snapshot = (
                self._latest, self._answered, self._recall_exposed, self._presentation, self._intro,
            )
            result = super().learner_action(action_id, kind, **kwargs)
            capture = result.get("observation")
            if replay or not capture:
                return result
            if retry is not None:
                if self._actions[action_id][0] != retry[0]:
                    self._rollback_capture(action_id, snapshot)
                    raise Rejected("OBSERVATION_ALREADY_BOUND", "RECONCILE")
                blocked = self._coordinate_activity(action_id, kind)
                if blocked is not None:
                    self._rollback_capture(action_id, snapshot)
                    return blocked
                saved_clock = retry[1]
                for target in (
                    result["observation"],
                    self._captures[action_id][0]["observation"],
                    self._actions[action_id][1]["observation"],
                ):
                    target.update(saved_clock)
                capture = result["observation"]
            payload = {
                "session_id": self._session,
                "id": action_id,
                "kind": kind,
                "observed_at": capture["observed_at"],
            }
            try:
                persisted = self.submission.call("observe", payload)
            except (OSError, ValueError, RuntimeError):
                persisted = {}
            status = persisted.get("status")
            if status in REJECTED_STATUSES:
                self._rollback_capture(action_id, snapshot)
                self._capture_retries.pop(action_id, None)
                raise Rejected(persisted.get("code", "OBSERVATION_REJECTED"), status)
            if status != "OK":
                request_hmac = self._rollback_capture(action_id, snapshot)
                if retry is None:
                    self._capture_retries[action_id] = (
                        request_hmac,
                        {key: capture[key] for key in CLOCK_FIELDS},
                    )
                return {"status": "PENDING", "code": "CAPTURE_NOT_DURABLE"}
            self._capture_retries.pop(action_id, None)
            return result

    def _check_activity_preconditions(self, kind, kwargs):
        if kind in PRESENTATION_KINDS | {"activity"} and self._exercise is not None:
            raise Rejected("EVIDENCE_BINDING_MISMATCH")
        if kind == "submit":
            text = kwargs.get("text", "")
            if self._exercise is None or self._exercise_id != kwargs.get("exercise_id") or not isinstance(text, str):
                raise Rejected("EVIDENCE_BINDING_MISMATCH")
            if self._answered:
                raise Rejected("OBSERVATION_ALREADY_BOUND", "RECONCILE")
            if not normalize(text):
                raise Rejected("OBSERVATION_REQUIRED")
        if kind in {"introduce", "encounter"} and (
            self._exercise is not None or self._presentation is None or kwargs.get("exercise_id") != self._presentation
        ):
            raise Rejected("EVIDENCE_BINDING_MISMATCH")

    def _coordinate_activity(self, action_id, kind):
        try:
            fenced = self.submission.call("activity", {"session_id": self._session, "id": action_id, "kind": kind})
        except (OSError, ValueError, RuntimeError):
            fenced = {}
        status = fenced.get("status")
        if status == "OK":
            return None
        if status in REJECTED_STATUSES:
            default_code = "SESSION_ALREADY_CLOSED" if status == "DENIED" else "ACTIVITY_REJECTED"
            raise Rejected(fenced.get("code", default_code), status)
        return {"status": "PENDING", "code": fenced.get("code", "ACTIVITY_NOT_DURABLE")}

    def _rollback_capture(self, action_id, snapshot):
        self._latest, self._answered, self._recall_exposed, self._presentation, self._intro = snapshot
        request_hmac = self._actions.pop(action_id)[0]
        self._captures.pop(action_id, None)
        self._observation_states.pop(action_id, None)
        return request_hmac

    def prepare_save(self, action_id, *, automatic=False):
        with self._lock:
            state = super().prepare_save(action_id, automatic=automatic)
            if state.get("status") == "ALREADY_CLOSED" and state.get("mode") == "session_end":
                return self.submission.recover_closed(self._session)
            return state

    def _stop(self, action_context):
        self._stopped = True
        self._pending_stop = self._preview = self._latest = None
        return self.submission.stop(self._session, action_context["id"])
