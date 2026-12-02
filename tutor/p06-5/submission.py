"""Private local submission workflow, called only by the authenticated learner channel."""
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid5

from consent import SaveIngress, clock, scope_for
from evidence import Rejected
from feedback import normalize
from ingress import MAX_ACTIONS, canonical_uuid
from planning import digest

COMMITTED = {"COMMITTED", "ALREADY_COMMITTED"}
OBSERVED_KINDS = {"submit", "introduce", "encounter", "activity"}
PRESENTATION_KINDS = {"begin_reading", "begin_recall", "hinted_recall", "present"}
FENCED_KINDS = PRESENTATION_KINDS | OBSERVED_KINDS
DISPOSITIONS = {"recover", "retry", "continue", "defer"}
CLOCK_FIELDS = ("observed_at", "local_date", "timezone", "utc_offset_seconds")
REJECTED_STATUSES = {"DENIED", "NOT_SAVED", "REJECTED"}


def _expires_at(observed_at, seconds=300):
    instant = datetime.fromisoformat(observed_at) + timedelta(seconds=seconds)
    return instant.astimezone(UTC).isoformat().replace("+00:00", "Z")


class Submission:
    def __init__(self, installation, resource, client, bearer, request, *, session_verifier=None):
        self.identity = (installation, resource, client, bearer)
        self.request = request
        self._session_verifier = session_verifier

    def call(self, operation, body):
        return self.request(scope_for(*self.identity, session_verifier=self._session_verifier), operation, body)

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

    def reconcile_manifest(self, reference, action_context, confirmation, proposal):
        return self.call("reconcile", reference | {
            "action": action_context,
            "confirmation": confirmation,
            "proposal": proposal,
        })

    def reconcile_activity(self, session, action_context, confirmation, proposal):
        return self.call("reconcile_activity", {
            "session_id": session,
            "action": action_context,
            "confirmation": confirmation,
            "proposal": proposal,
        })

    def stop(self, session, action_context, confirmation, proposal):
        try:
            stopped = self.call("stop", {
                "session_id": session,
                "action": action_context,
                "confirmation": confirmation,
                "proposal": proposal,
            })
        except (OSError, ValueError, RuntimeError):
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
        self._last_snapshot_state = None
        self._snapshot_binding = None
        self._reconcile_preview = None
        self._manifest_reconcile_preview = None

        def prepare_or_authorize(scope, operation, body):
            if operation == "issue":
                payload = dict(body)
                if self._snapshot_binding is not None:
                    payload["expected_activity_revision"] = self._snapshot_binding[0]
                    payload["expected_activity_digest"] = self._snapshot_binding[1]
                    self._snapshot_binding = None
                return submission.call("authorize", payload)
            if operation == "snapshot":
                snap = submission.call("snapshot", body)
                if "activity_revision" in snap and "activity_digest" in snap:
                    self._last_snapshot_state = (snap["activity_revision"], snap["activity_digest"])
                return snap
            return request(scope, operation, body)

        super().__init__(*args, request=prepare_or_authorize, **kwargs)
        self._capture_retries = {}

    def learner_action(self, action_id, kind, **kwargs):
        with self._lock:
            if action_id in self._capture_retries and kind not in OBSERVED_KINDS:
                self._live()
                raise Rejected("OBSERVATION_ALREADY_BOUND", "RECONCILE")
            if kind == "leave":
                return self._leave_action(action_id, kwargs)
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
                    ex_id = (
                        str(uuid5(UUID(action_id), f"p06-5-exercise:{kind}"))
                        if kind in PRESENTATION_KINDS
                        else (kwargs.get("exercise_id") if kind != "activity" else None)
                    )
                    blocked = self._coordinate_activity("activity", action_id, kind, ex_id)
                    if blocked is not None:
                        return blocked
            snapshot = (
                self._exercise, self._skill, self._source, self._exercise_id,
                self._presentation, self._mode, self._intro, self._latest,
                self._answered, self._recall_exposed,
            )
            try:
                result = super().learner_action(action_id, kind, **kwargs)
            except Rejected:
                if not replay and retry is None:
                    self._best_effort_reject(action_id, kind)
                raise
            if replay:
                return result
            if kind in PRESENTATION_KINDS:
                ex_id = str(uuid5(UUID(action_id), f"p06-5-exercise:{kind}"))
                if kind == "present":
                    self._presentation = ex_id
                else:
                    self._exercise_id = ex_id
                result["exercise_id"] = ex_id
                self._actions[action_id][1]["exercise_id"] = ex_id
                blocked = self._coordinate_activity("present_activity", action_id, kind, ex_id)
                if blocked is not None:
                    self._rollback_presentation(action_id, snapshot)
                    return blocked
                return result
            capture = result.get("observation")
            if not capture:
                return result
            ex_id = capture["exercise_id"] if kind != "activity" else None
            if retry is not None:
                if self._actions[action_id][0] != retry[0]:
                    self._rollback_capture(action_id, snapshot)
                    raise Rejected("OBSERVATION_ALREADY_BOUND", "RECONCILE")
                blocked = self._coordinate_activity("activity", action_id, kind, ex_id)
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
            uncertain = False
            try:
                persisted = self.submission.call("observe", payload)
            except TimeoutError:
                uncertain = True
                persisted = {}
            except (OSError, ValueError, RuntimeError):
                persisted = {}
            status = persisted.get("status")
            if status in REJECTED_STATUSES:
                self._rollback_capture(action_id, snapshot)
                self._capture_retries.pop(action_id, None)
                self._best_effort_reject(action_id, kind)
                raise Rejected(persisted.get("code", "OBSERVATION_REJECTED"), status)
            if status != "OK":
                if uncertain:
                    try:
                        self.submission.call("uncertain", {"session_id": self._session, "id": action_id})
                    except (OSError, ValueError, RuntimeError):
                        pass
                request_hmac = self._rollback_capture(action_id, snapshot)
                if retry is None:
                    self._capture_retries[action_id] = (
                        request_hmac,
                        {key: capture[key] for key in CLOCK_FIELDS},
                    )
                return {"status": "PENDING", "code": "CAPTURE_NOT_DURABLE"}
            self._capture_retries.pop(action_id, None)
            return result

    def _leave_action(self, action_id, kwargs):
        ex_id = self._exercise_id
        had_exercise = self._exercise is not None and ex_id == kwargs.get("exercise_id")
        was_pending_stop = bool(self._pending_stop)
        snapshot = (
            self._exercise, self._skill, self._source, self._exercise_id,
            self._presentation, self._mode, self._intro, self._latest,
            self._answered, self._recall_exposed,
        )
        result = super().learner_action(action_id, "leave", **kwargs)
        if had_exercise and not was_pending_stop:
            try:
                ack = self.submission.call("leave_activity", {
                    "session_id": self._session,
                    "id": action_id,
                    "exercise_id": ex_id,
                })
            except (OSError, ValueError, RuntimeError):
                ack = {}
            if ack.get("status") != "OK":
                self._rollback_presentation(action_id, snapshot)
                return {"status": "PENDING", "code": "ACTIVITY_NOT_DURABLE"}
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

    def _coordinate_activity(self, operation, action_id, kind, exercise_id):
        try:
            fenced = self.submission.call(operation, {
                "session_id": self._session,
                "id": action_id,
                "kind": kind,
                "exercise_id": exercise_id,
            })
        except (OSError, ValueError, RuntimeError):
            fenced = {}
        status = fenced.get("status")
        if status == "OK":
            return None
        if status in REJECTED_STATUSES:
            default_code = "SESSION_ALREADY_CLOSED" if status == "DENIED" else "ACTIVITY_REJECTED"
            raise Rejected(fenced.get("code", default_code), status)
        return {"status": "PENDING", "code": fenced.get("code", "ACTIVITY_NOT_DURABLE")}

    def _best_effort_reject(self, action_id, kind):
        try:
            self.submission.call("reject_activity", {
                "session_id": self._session,
                "id": action_id,
                "kind": kind,
            })
        except (OSError, ValueError, RuntimeError):
            pass

    def _rollback_presentation(self, action_id, snapshot):
        (
            self._exercise, self._skill, self._source, self._exercise_id,
            self._presentation, self._mode, self._intro, self._latest,
            self._answered, self._recall_exposed,
        ) = snapshot
        self._actions.pop(action_id, None)

    def _rollback_capture(self, action_id, snapshot):
        (
            self._exercise, self._skill, self._source, self._exercise_id,
            self._presentation, self._mode, self._intro, self._latest,
            self._answered, self._recall_exposed,
        ) = snapshot
        request_hmac = self._actions.pop(action_id)[0]
        self._captures.pop(action_id, None)
        self._observation_states.pop(action_id, None)
        return request_hmac

    def prepare_save(self, action_id, *, automatic=False):
        with self._lock:
            self._last_snapshot_state = None
            state = super().prepare_save(action_id, automatic=automatic)
            if state.get("status") == "ALREADY_CLOSED" and state.get("mode") == "session_end":
                return self.submission.recover_closed(self._session)
            if state.get("manifest") is not None and self._last_snapshot_state is not None:
                self._snapshot_binding = self._last_snapshot_state
            else:
                self._snapshot_binding = None
            return state

    def independent_review_request(self, confirmation_id, displayed_digest):
        """Export the exact candidate for an independent approval authority.

        The confirmation fields describe the requested approval. This method
        issues no consent, invokes no write transport and consumes the local preview.
        """
        with self._lock:
            preview, self._preview = self._preview, None
            binding, self._snapshot_binding = self._snapshot_binding, None
            if self._stopped or preview is None or binding is None:
                raise ValueError("REVIEW_PROPOSAL_REQUIRED")
            self._live()
            scope, action, manifest = preview
            if (scope_for(*self._context, session_verifier=self._session_verifier) != scope
                    or digest(manifest) != displayed_digest):
                raise ValueError("REVIEW_PROPOSAL_MISMATCH")
            body = self._authorization_body(confirmation_id, displayed_digest, action, manifest)
            body.update(expected_activity_revision=binding[0], expected_activity_digest=binding[1])
            return scope, body

    def prepare_manifest_reconciliation(self, reference, action_id, *, expires_seconds=300):
        with self._lock:
            if self._stopped:
                return {"status": "REJECTED", "code": "INTERACTION_ENDED"}
            if not self._opened:
                return {"status": "REJECTED", "code": "NO_ACTIVE_INTERACTION"}
            zone = self._live()
            action_id = canonical_uuid(action_id)
            scope = scope_for(*self._context, session_verifier=self._session_verifier)
            meta = self.submission.call("list", {"session_id": self._session})
            if meta.get("status") != "OK":
                return meta
            action_context = {"id": action_id, "kind": "reconcile", **clock(zone)}
            proposal = {
                "version": "p06-5-manifest-reconciliation-v1",
                "owner_id": scope["owner_id"],
                "installation_id": scope["installation_id"],
                "resource": scope["resource"],
                "client": scope["client"],
                "auth_session_id": scope["auth_session_id"],
                "session_id": self._session,
                "manifest_id": reference["manifest_id"],
                "manifest_digest": reference["manifest_digest"],
                "action_id": action_id,
                "expected_owner_revision": meta["owner_revision"],
                "expected_session_revision": meta["session_revision"],
                "expected_activity_revision": meta["activity_revision"],
                "expected_activity_digest": meta["activity_digest"],
                "disposition": "reconcile_manifest",
                "expires_at": _expires_at(action_context["observed_at"], expires_seconds),
            }
            prop_digest = digest(proposal)
            self._manifest_reconcile_preview = (scope, reference, action_context, proposal)
            return {
                "status": "CONFIRMATION_REQUIRED",
                "proposal": proposal,
                "proposal_digest": prop_digest,
            }

    def confirm_manifest_reconciliation(self, confirmation_id, displayed_digest, *, approved):
        with self._lock:
            if self._stopped or approved is not True or not self._manifest_reconcile_preview:
                self._manifest_reconcile_preview = None
                return {"status": "REJECTED", "code": "CONFIRMATION_REQUIRED"}
            self._live()
            scope, reference, action_context, proposal = self._manifest_reconcile_preview
            self._manifest_reconcile_preview = None
            if scope_for(*self._context, session_verifier=self._session_verifier) != scope or digest(proposal) != displayed_digest:
                return {"status": "REJECTED", "code": "CONFIRMATION_MISMATCH"}
            confirmation = {
                "id": canonical_uuid(confirmation_id),
                "decision": "approved",
                "proposal_digest": displayed_digest,
            }
            return self.submission.reconcile_manifest(reference, action_context, confirmation, proposal)

    def prepare_activity_reconciliation(self, action_id, disposition, reason, *,
                                        activity_ids=None, expires_seconds=300):
        with self._lock:
            if self._stopped:
                return {"status": "REJECTED", "code": "INTERACTION_ENDED"}
            if not self._opened:
                return {"status": "REJECTED", "code": "NO_ACTIVE_INTERACTION"}
            if disposition not in DISPOSITIONS:
                return {"status": "REJECTED", "code": "INVALID_DISPOSITION"}
            zone = self._live()
            action_id = canonical_uuid(action_id)
            scope = scope_for(*self._context, session_verifier=self._session_verifier)
            snap = self.submission.call("snapshot", {"session_id": self._session})
            if "activity_revision" not in snap or "activity_digest" not in snap:
                return snap
            pending_rows = snap.get("pending_activities", [])
            if activity_ids is not None:
                selected_ids = {canonical_uuid(item) for item in activity_ids}
                target_rows = [row for row in pending_rows if row["activity_id"] in selected_ids]
            else:
                target_rows = list(pending_rows)
            if not target_rows:
                return {"status": "REJECTED", "code": "NO_PENDING_ACTIVITIES"}
            action_context = {"id": action_id, "kind": "reconcile_activity", **clock(zone)}
            act_list = sorted(row["activity_id"] for row in target_rows)
            obs_list = sorted(row["observation_id"] for row in target_rows if row.get("observation_id"))
            proposal = {
                "version": "p06-5-activity-reconciliation-v1",
                "owner_id": scope["owner_id"],
                "installation_id": scope["installation_id"],
                "resource": scope["resource"],
                "client": scope["client"],
                "auth_session_id": scope["auth_session_id"],
                "session_id": self._session,
                "action_id": action_id,
                "expected_owner_revision": snap["owner_revision"],
                "expected_session_revision": snap.get("session_revision") if "session_revision" in snap else (
                    snap["checkpoint"]["revision"] if snap.get("checkpoint") else None
                ),
                "expected_activity_revision": snap["activity_revision"],
                "expected_activity_digest": snap["activity_digest"],
                "activity_ids": act_list,
                "observation_ids": obs_list,
                "disposition": disposition,
                "reason": reason,
                "expires_at": _expires_at(action_context["observed_at"], expires_seconds),
            }
            prop_digest = digest(proposal)
            self._reconcile_preview = (scope, action_context, proposal)
            return {
                "status": "CONFIRMATION_REQUIRED",
                "proposal": proposal,
                "proposal_digest": prop_digest,
                "pending_activities": target_rows,
            }

    def confirm_activity_reconciliation(self, confirmation_id, displayed_digest, *, approved):
        with self._lock:
            if self._stopped or approved is not True or not self._reconcile_preview:
                self._reconcile_preview = None
                return {"status": "REJECTED", "code": "CONFIRMATION_REQUIRED"}
            self._live()
            scope, action_context, proposal = self._reconcile_preview
            self._reconcile_preview = None
            if scope_for(*self._context, session_verifier=self._session_verifier) != scope or digest(proposal) != displayed_digest:
                return {"status": "REJECTED", "code": "CONFIRMATION_MISMATCH"}
            confirmation = {
                "id": canonical_uuid(confirmation_id),
                "decision": "approved",
                "proposal_digest": displayed_digest,
            }
            return self.submission.reconcile_activity(self._session, action_context, confirmation, proposal)

    def _stop(self, action_context):
        self._stopped = True
        self._pending_stop = self._preview = self._latest = None
        self._reconcile_preview = self._manifest_reconcile_preview = self._snapshot_binding = None
        try:
            meta = self.submission.call("list", {"session_id": self._session})
        except (OSError, ValueError, RuntimeError):
            return {"status": "PENDING", "code": "STOP_READBACK_UNAVAILABLE", "session_id": self._session}
        if meta.get("status") != "OK":
            return meta
        scope = scope_for(*self._context, session_verifier=self._session_verifier)
        proposal = {
            "version": "p06-5-stop-v1",
            "owner_id": scope["owner_id"],
            "installation_id": scope["installation_id"],
            "resource": scope["resource"],
            "client": scope["client"],
            "auth_session_id": scope["auth_session_id"],
            "session_id": self._session,
            "action_id": action_context["id"],
            "expected_owner_revision": meta["owner_revision"],
            "expected_session_revision": meta["session_revision"],
            "expected_activity_revision": meta["activity_revision"],
            "expected_activity_digest": meta["activity_digest"],
            "disposition": "stop",
            "expires_at": _expires_at(action_context["observed_at"]),
        }
        prop_digest = digest(proposal)
        confirmation = {
            "id": str(uuid5(UUID(action_context["id"]), "p06-5-stop-confirm:" + prop_digest)),
            "decision": "approved",
            "proposal_digest": prop_digest,
        }
        return self.submission.stop(self._session, action_context, confirmation, proposal)
