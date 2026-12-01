"""Local synthetic reference bridge. Not a platform transport or live access grant.

Only the operator-owned native channel receives NativeBridge. The separately
registered model callback is route_only; Python object isolation is not a
sandbox. Never register the native object or its methods as model tools.
"""
import json
from threading import RLock

MAX_PRIVATE_BYTES = 1024 * 1024
MAX_PROPOSAL_BYTES = 4096
ROUTE_STATUSES = frozenset({
    "DISCUSSION", "OK", "PROPOSAL_ONLY", "CONFIRM_ACTION",
    "ASSESSMENT_CONTEXT_REQUIRED", "ASSESSMENT_CONTEXT_ACTIVE",
    "INTERACTION_ENDED", "EXACT_EXERCISE_REQUIRED", "SCOPE_MISMATCH",
    "UNAVAILABLE", "UNSUPPORTED_ROUTE", "REJECTED", "PENDING",
    "SELECT_SESSION", "ACTIVE_CHECKPOINT", "PAUSED_CHECKPOINT",
    "NO_MATCHING_SESSION", "CURRENT_UNSAVED",
})
UNAVAILABLE = {"status": "PENDING", "code": "BRIDGE_RESULT_UNAVAILABLE"}


def _copy(value, limit=MAX_PRIVATE_BYTES):
    encoded = json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
    if len(encoded) > limit:
        raise ValueError("bounded result required")
    return json.loads(encoded)


class NativeBridge:
    """Delegates native actions to an already constructed private DurableIngress.

    Caller is responsible for authenticating the separate native channel,
    rendering the exact private preview and retaining stable action IDs.
    This class is not an authentication or authorization implementation.
    """

    def __init__(self, ingress, session, *, settings=None):
        self._ingress = ingress
        self._settings = settings
        self._session = session
        self._lock = RLock()
        self._preview = None
        self._observation = None
        self._reference = None

    def _private(self, fn, *args, **kwargs):
        try:
            result = _copy(fn(*args, **kwargs))
            if not isinstance(result, dict):
                return dict(UNAVAILABLE)
            return result
        except Exception:
            # Exception strings may contain private data; never return or log them.
            return dict(UNAVAILABLE)

    def action(self, action_id, kind, **kwargs):
        with self._lock:
            self._preview = None
            self._observation = None
            result = self._private(self._ingress.learner_action, action_id, kind, **kwargs)
            obs = result.get("observation")
            if isinstance(obs, dict) and isinstance(obs.get("observation_id"), str):
                self._observation = obs["observation_id"]
            return result

    def validate_current(self, proposal):
        with self._lock:
            self._preview = None
            if self._observation is None:
                return {"status": "PENDING", "code": "OBSERVATION_REQUIRED"}
            return self._private(self._ingress.validate, self._observation, proposal)

    def prepare_save(self, action_id, *, automatic=False):
        with self._lock:
            self._preview = None
            result = self._private(self._ingress.prepare_save, action_id, automatic=automatic)
            if (result.get("session_id") == self._session
                    and isinstance(result.get("manifest"), dict)
                    and isinstance(result.get("proposal_digest"), str)):
                self._preview = ("save", result["proposal_digest"])
            return result

    def discard_save_review(self, displayed_digest):
        """Invalidate a matching local review without issuing authority or execution."""
        with self._lock:
            if self._preview == ("save", displayed_digest):
                self._preview = None

    def confirm_save(self, confirmation_id, displayed_digest, *, approved):
        with self._lock:
            expected, self._preview = self._preview, None
            if approved is not True or expected != ("save", displayed_digest):
                return {"status": "REJECTED", "code": "CONFIRMATION_REQUIRED_OR_MISMATCH"}
            result = self._private(self._ingress.confirm, confirmation_id, displayed_digest, approved=True)
            if result.get("status") == "REGISTERED":
                try:
                    self._reference = {"session_id": self._session,
                                       "manifest_id": result["manifest_id"],
                                       "manifest_digest": result["manifest_digest"]}
                except KeyError:
                    return dict(UNAVAILABLE)
            return result

    def resume_registered(self):
        with self._lock:
            self._preview = None
            if self._reference is None:
                return {"status": "PENDING", "code": "EXACT_REFERENCE_REQUIRED"}
            return self._private(self._ingress.submission.resume, dict(self._reference))

    def recover_closed(self):
        with self._lock:
            return self._private(self._ingress.submission.recover_closed, self._session)

    def settings_action(self, operation, action_id=None):
        """Native settings only; the existing Settings object owns authorization."""
        with self._lock:
            self._preview = None
            if self._settings is None or operation not in ("state", "enable", "disable"):
                return {"status": "PENDING", "code": "SETTINGS_UNAVAILABLE"}
            return self._private(self._settings.learner_action, operation, action_id)

    def list_registered(self):
        """Private bounded read, never an implicit selection or execution."""
        with self._lock:
            result = self._private(self._ingress.submission.call, "list",
                                   {"session_id": self._session})
            if result.get("status") != "OK":
                return result
            if (result.get("session_id") != self._session
                    or not isinstance(result.get("manifests"), list)
                    or len(result["manifests"]) > 21):
                return dict(UNAVAILABLE)
            return result

    def select_registered(self, manifest_id, manifest_digest):
        """Select an exact listed reference and read it; do not execute here."""
        with self._lock:
            self._preview = self._reference = None
            result = self.list_registered()
            if result.get("status") != "OK":
                return result
            matches = [row for row in result["manifests"] if isinstance(row, dict)
                       and isinstance(manifest_id, str) and isinstance(manifest_digest, str)
                       and row.get("manifest_id") == manifest_id
                       and row.get("manifest_digest") == manifest_digest]
            if len(matches) != 1:
                return {"status": "PENDING", "code": "EXACT_REFERENCE_REQUIRED"}
            reference = {"session_id": self._session, "manifest_id": manifest_id,
                         "manifest_digest": manifest_digest}
            state = self._private(self._ingress.submission.read, reference)
            if state.get("session_id") == self._session and isinstance(state.get("receipts"), list):
                self._reference = reference
            return state

    def prepare_manifest_reconciliation(self, action_id):
        with self._lock:
            self._preview = None
            if self._reference is None:
                return {"status": "PENDING", "code": "EXACT_REFERENCE_REQUIRED"}
            result = self._private(self._ingress.prepare_manifest_reconciliation,
                                   dict(self._reference), action_id)
            return self._retain_review("manifest", result)

    def prepare_activity_reconciliation(self, action_id, disposition, reason, *, activity_ids=None):
        with self._lock:
            self._preview = None
            result = self._private(self._ingress.prepare_activity_reconciliation,
                                   action_id, disposition, reason, activity_ids=activity_ids)
            return self._retain_review("activity", result)

    def _retain_review(self, kind, result):
        proposal = result.get("proposal")
        if (result.get("status") == "CONFIRMATION_REQUIRED" and isinstance(proposal, dict)
                and proposal.get("session_id") == self._session
                and isinstance(result.get("proposal_digest"), str)):
            self._preview = (kind, result["proposal_digest"])
        return result

    def confirm_reconciliation(self, kind, confirmation_id, displayed_digest, *, approved):
        with self._lock:
            expected, self._preview = self._preview, None
            if (kind not in ("manifest", "activity") or approved is not True
                    or expected != (kind, displayed_digest)):
                return {"status": "REJECTED", "code": "CONFIRMATION_REQUIRED_OR_MISMATCH"}
            confirm = (self._ingress.confirm_manifest_reconciliation if kind == "manifest"
                       else self._ingress.confirm_activity_reconciliation)
            result = self._private(confirm, confirmation_id, displayed_digest, approved=True)
            # After any decision, obtain a fresh selection before another execution.
            self._reference = None
            return result

    def model_callback(self):
        """Register only this callback. Never expose private preview or raw route."""
        def route_only(candidate=None):
            with self._lock:
                try:
                    candidate = _copy(candidate, MAX_PROPOSAL_BYTES)
                    if candidate is not None and (
                        not isinstance(candidate, dict) or set(candidate) - {"name", "scope"}
                        or not isinstance(candidate.get("name"), str)
                        or not isinstance(candidate.get("scope", {}), dict)
                    ):
                        return {"status": "REJECTED"}
                    result = self._ingress.route(candidate)
                    status = result.get("status")
                    return {"status": status if isinstance(status, str) and status in ROUTE_STATUSES
                            else "UNAVAILABLE"}
                except Exception:
                    return {"status": "UNAVAILABLE"}
        return route_only
