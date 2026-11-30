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

    def __init__(self, ingress, session):
        self._ingress = ingress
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
                self._preview = result["proposal_digest"]
            return result

    def confirm_save(self, confirmation_id, displayed_digest, *, approved):
        with self._lock:
            expected, self._preview = self._preview, None
            if approved is not True or expected is None or displayed_digest != expected:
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
            if self._reference is None:
                return {"status": "PENDING", "code": "EXACT_REFERENCE_REQUIRED"}
            return self._private(self._ingress.submission.resume, dict(self._reference))

    def recover_closed(self):
        with self._lock:
            return self._private(self._ingress.submission.recover_closed, self._session)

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
