"""Native-only consent workflow. Export the inherited routing and evidence proposal methods to the model."""
import json
import re
from datetime import UTC, datetime
from uuid import UUID, uuid5

from evidence import Rejected
from feedback import normalize
from ingress import Ingress, canonical_uuid, native_session
from planning import CLOCK, digest, prepare, SYNTHETIC, LIFECYCLE_POLICIES
from routing import action

MODES = {
    "SAVE_PROGRESS": "manual",
    "END_SESSION": "session_end",
    "END_WITHOUT_SAVE": "stop",
}
PAUSE = re.compile(
    r"(?:please )?pause (?:the |this |my )?session and save(?: (?:my )?progress)?"
    r"|(?:hãy )?tạm dừng (?:buổi học )?(?:và )?lưu(?: tiến độ)?"
)
STOP = re.compile(
    r"(?:please )?(?:end|finish|close) (?:the |this |my )?(?:study|learning) session without saving"
    r"|let's stop here without saving|(?:hãy )?kết thúc buổi học không cần lưu"
)


def clock(zone):
    instant = datetime.now(UTC)
    local = instant.astimezone(zone)
    return dict(zip(CLOCK, (instant.isoformat().replace("+00:00", "Z"), local.date().isoformat(),
                            zone.key, int(local.utcoffset().total_seconds())), strict=True))


def scope_for(installation, resource, client, bearer, *, session_verifier=None):
    verifier = native_session if session_verifier is None else session_verifier
    owner, auth_session, expiry = verifier(bearer)
    return {"installation_id": canonical_uuid(installation), "resource": resource, "client": client,
            "owner_id": canonical_uuid(owner), "auth_session_id": canonical_uuid(auth_session),
            "jwt_expiry": expiry}


def resolve_session(request, scope, selectors, *, current=None, topics=None):
    """Use trusted current context, exact UUID or one scoped candidate. Never select by recency."""
    if current and all(current.get(key) == value for key, value in selectors.items()):
        return {"status": "SELECTED", "session_id": current["session_id"]}
    if "session_id" in selectors:
        snapshot = request(scope, "snapshot", {"session_id": selectors["session_id"]})
        record = snapshot.get("checkpoint")
        if not record:
            return {"status": "NO_MATCHING_SESSION" if snapshot["status"] == "OK" else "UNAVAILABLE"}
        candidates, incomplete = [record], False
    else:
        page = request(scope, "candidates", {"skill": selectors.get("skill")})
        if page["status"] != "OK":
            return {"status": "UNAVAILABLE"}
        candidates, incomplete = page["choices"], page["incomplete"]
    choices = []
    for row in candidates[:10]:
        topic = (topics or {}).get((row["session_id"], row["revision"]))
        if "topic_id" in selectors and topic is None:
            return {"status": "TOPIC_SCOPE_UNAVAILABLE"}
        record = row | {"topic_id": topic}
        if all(record.get(key) == value for key, value in selectors.items()):
            fields = ("session_id", "status", "skill", "topic_id", "revision", "current_item",
                      "next_action", "opened_at", "closed_at")
            choices.append({key: record[key] for key in fields})
    if len(choices) > 1 or incomplete:
        return {"status": "SELECT_SESSION", "choices": choices, "incomplete": incomplete}
    if not choices:
        return {"status": "NO_MATCHING_SESSION"}
    return {"status": "SELECTED", "session_id": choices[0]["session_id"], "revision": choices[0]["revision"]}


class Settings:
    """Separately protected native settings entry point. The model transport has no reference to it."""

    def __init__(self, installation, resource, client, bearer, request):
        self._context = (installation, resource, client, bearer)
        self._request = request

    def learner_action(self, operation, action_id=None):
        if operation not in {"enable", "disable", "state"}:
            raise ValueError("unsupported settings action")
        body = {} if operation == "state" else {"action": {"id": canonical_uuid(action_id), "kind": operation}}
        return self._request(scope_for(*self._context), operation, body)


class SaveIngress(Ingress):
    """One isolated native interaction. Confirmation matches the exact private material shown to the learner."""

    def __init__(self, installation, session, bearer, authority, catalog, reader, corpus, *,
                 resource, client, request, opening_checkpoint, receipts=None, session_verifier=None, lifecycle_policy=SYNTHETIC):
        super().__init__(installation, session, bearer, authority, catalog, reader, corpus,
                         session_verifier=session_verifier)
        self._context = (installation, resource, client, bearer)
        self._request = request
        if lifecycle_policy not in LIFECYCLE_POLICIES:
            raise ValueError("LIFECYCLE_POLICY_DENIED")
        self._lifecycle_policy = lifecycle_policy
        self._opening_checkpoint = json.loads(json.dumps(opening_checkpoint))
        self._opening = None
        self._save_actions = {}
        self._observation_states = {}
        self._preview = None
        self._stopped = False
        self._pending_stop = None
        self._receipts = receipts  # Trusted receipt reconciler for work dispatched before entering the local lab.

    def learner_action(self, action_id, kind, **kwargs):
        with self._lock:
            if self._stopped:
                raise Rejected("INTERACTION_ENDED")
            if self._pending_stop and kind != "leave":
                self._live()
                return {"status": "END_WITHOUT_SAVE_PENDING"}
            replay = action_id in self._actions
            result = super().learner_action(action_id, kind, **kwargs)
            if replay:
                return result
            if kind == "leave" and self._pending_stop:
                return self._stop(self._pending_stop)
            if kind != "leave":
                self._save_actions.clear()
                self._preview = None
            if kind == "open":
                self._opening = {"id": action_id, "checkpoint": self._opening_checkpoint,
                                 **{key: result["observation"][key] for key in CLOCK}}
            if kind in {"submit", "introduce", "encounter", "activity"}:
                self._observation_states[action_id] = {"id": action_id, "reason": "EVIDENCE_PENDING", "required": True}
            if kind == "message":
                message = normalize(kwargs.get("text", "")).rstrip(".!")
                command = action(message)
                mode = MODES.get(command.name) if command else None
                if STOP.fullmatch(message):
                    mode = "stop"
                elif PAUSE.fullmatch(message):
                    mode = "pause_save"
                if mode and command and (command.scope.get("session_id", self._session) != self._session
                                         or command.scope.get("skill", self._skill) != self._skill):
                    # An authenticated, exact selection must be resolved before another interaction can act.
                    return {"status": "SESSION_SELECTION_REQUIRED"}
                if mode:
                    self._save_actions[action_id] = {"id": action_id, "kind": mode, **clock(self._live())}
                    if mode == "stop":
                        if self._exercise is not None:
                            self._pending_stop = self._save_actions[action_id]
                            return {"status": "END_WITHOUT_SAVE_PENDING"}
                        return self._stop(self._save_actions[action_id])
            return result

    def route(self, candidate=None):
        with self._lock:
            if self._stopped:
                return {"status": "INTERACTION_ENDED"}
            return super().route(candidate)

    def validate(self, observation_id, proposal):
        with self._lock:
            if self._stopped:
                return {"status": "REJECTED", "code": "INTERACTION_ENDED"}
            result = super().validate(observation_id, proposal)
            if observation_id in self._observation_states and result["status"] == "PENDING":
                self._observation_states[observation_id]["reason"] = result["code"]
            return result

    def _stop(self, action_context):
        self._stopped = True
        self._pending_stop = None
        self._preview = None
        self._latest = None
        body = {"session_id": self._session, "action": action_context}
        stored = self._request(scope_for(*self._context, session_verifier=self._session_verifier), "stop", body)
        if stored["status"] != "OK":
            return {"status": "STOPPED_LOCALLY", "authoritative_state": "UNAVAILABLE"}
        disposition = "NO_LOCAL_SUBMISSION_IN_FLIGHT"
        if self._receipts:
            try:
                disposition = self._receipts(self._session)
            except (OSError, ValueError):
                disposition = "UNKNOWN"
            if disposition != "UNKNOWN":
                refreshed = self._request(scope_for(*self._context, session_verifier=self._session_verifier), "snapshot", {"session_id": self._session})
                if refreshed["status"] == "OK":
                    stored = refreshed
                else:
                    return {"status": "STOPPED_LOCALLY", "authoritative_state": "UNAVAILABLE",
                            "prior_submission": disposition}
        return {"status": "ENDED_WITHOUT_SAVE" if disposition != "UNKNOWN" else "RECEIPT_RECONCILIATION_REQUIRED",
                "checkpoint": stored["checkpoint"], "owner_revision": stored["owner_revision"],
                "prior_submission": disposition}

    def prepare_save(self, action_id, *, automatic=False):
        with self._lock:
            if self._stopped:
                return {"status": "REJECTED", "code": "INTERACTION_ENDED"}
            if not self._opened:
                return {"status": "REJECTED", "code": "NO_ACTIVE_INTERACTION"}
            if self._exercise is not None:
                return {"status": "PENDING", "code": "ASSESSMENT_CONTEXT_ACTIVE"}
            zone = self._live()
            scope = scope_for(*self._context, session_verifier=self._session_verifier)
            native = self._save_actions.get(action_id)
            if automatic:
                # A native observer may ask for standing-consent evaluation after a captured outcome.
                if native or action_id not in self._observation_states:
                    return {"status": "REJECTED", "code": "ACTION_NOT_AUTHORIZED"}
                capture, _ = self._captures[action_id]
                native = {"id": action_id, "kind": "auto", **{key: capture["observation"][key] for key in CLOCK}}
            if native is None or native["kind"] == "stop":
                return {"status": "REJECTED", "code": "ACTION_NOT_AUTHORIZED"}
            if scope["owner_id"] != self._connection[1] or scope["auth_session_id"] != self._connection[3]:
                return {"status": "REJECTED", "code": "AUTH_CONTEXT_REQUIRED"}
            snapshot = self._request(scope, "snapshot", {"session_id": self._session})
            if snapshot["status"] != "OK":
                return snapshot
            if automatic and not snapshot["auto_save"]:
                return {"status": "REJECTED", "code": "AUTO_SAVE_DISABLED"}
            # If the source clock/zone changed, require reconciliation with the next authenticated interaction.
            if native["timezone"] != zone.key:
                return {"status": "PENDING", "code": "ACTION_TIMEZONE_CHANGED"}
            capture_order = {key: position for position, key in enumerate(self._captures)}
            for row in snapshot["observations"]:
                row["capture_order"] = capture_order.get(row["reference"]["id"], -1)
            attested = {row["reference"]["id"] for row in snapshot["observations"]}
            pending = [state for key, state in self._observation_states.items() if key not in attested]
            try:
                report = prepare(scope, self._session, snapshot, native["kind"], native, self._opening, pending,
                                 lifecycle_policy=self._lifecycle_policy)
            except (ValueError, KeyError, TypeError):
                self._preview = None
                return {"status": "PENDING", "code": "CHECKPOINT_OR_PLAN_UNAVAILABLE"}
            if report["manifest"]:
                self._preview = (scope, native, report["manifest"])
                report["proposal_digest"] = digest(report["manifest"])
            else:
                self._preview = None
            # Only the native confirmation UI sees the preview. Copy it away from the retained manifest.
            return json.loads(json.dumps(report))

    def _authorization_body(self, confirmation_id, displayed_digest, action_context, manifest):
        confirmation_id = canonical_uuid(confirmation_id)
        grant_id = str(uuid5(UUID(confirmation_id), "p06-4-grant-v1:" + displayed_digest))
        return {"session_id": self._session, "grant_id": grant_id, "action": action_context,
                "manifest": manifest, "opening": self._opening,
                "confirmation": {"id": confirmation_id, "decision": "approved",
                                 "proposal_digest": displayed_digest}}

    def confirm(self, confirmation_id, displayed_digest, *, approved):
        with self._lock:
            if self._stopped or approved is not True or not self._preview:
                self._preview = None
                return {"status": "REJECTED", "code": "CONFIRMATION_REQUIRED"}
            self._live()
            scope, native, manifest = self._preview
            self._preview = None
            if scope_for(*self._context, session_verifier=self._session_verifier) != scope or digest(manifest) != displayed_digest:
                return {"status": "REJECTED", "code": "CONFIRMATION_MISMATCH"}
            body = self._authorization_body(confirmation_id, displayed_digest, native, manifest)
            return self._request(scope, "issue", body)
