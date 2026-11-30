"""Private local submission workflow, called only by the authenticated learner channel."""
from consent import SaveIngress, scope_for

COMMITTED = {"COMMITTED", "ALREADY_COMMITTED"}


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
        self._capture_pending = {}

    def learner_action(self, action_id, kind, **kwargs):
        with self._lock:
            result = super().learner_action(action_id, kind, **kwargs)
            capture = result.get("observation")
            if kind in {"submit", "introduce", "encounter", "activity"} and capture:
                self._capture_pending[action_id] = {
                    "session_id": self._session, "id": action_id, "kind": kind, "observed_at": capture["observed_at"],
                }
                try:
                    self._persist_captures()
                except (OSError, ValueError):
                    return result | {"durable_capture": "PENDING"}
            return result

    def _persist_captures(self):
        for action_id, capture in list(self._capture_pending.items()):
            if self.submission.call("observe", capture).get("status") != "OK":
                raise ValueError("CAPTURE_NOT_DURABLE")
            del self._capture_pending[action_id]

    def prepare_save(self, action_id, *, automatic=False):
        with self._lock:
            # Preserve the predecessor's zero-read protected mode.
            if self._exercise is None and not self._stopped:
                try:
                    self._persist_captures()
                except (OSError, ValueError):
                    return {"status": "PENDING", "code": "CAPTURE_NOT_DURABLE"}
            state = super().prepare_save(action_id, automatic=automatic)
            if state.get("status") == "ALREADY_CLOSED" and state.get("mode") == "session_end":
                return self.submission.recover_closed(self._session)
            return state

    def _stop(self, action_context):
        self._stopped = True
        self._pending_stop = self._preview = self._latest = None
        return self.submission.stop(self._session, action_context["id"])
