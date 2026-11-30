"""Disposable native learner ingress. The model can supply only a routing or evidence proposal."""
import base64
import hmac
import json
import re
from datetime import UTC, datetime
from secrets import token_bytes
from threading import RLock
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from contract import wire
from evidence import (
    ACTIVITY,
    ITEM,
    MAX_DOCUMENT,
    QUESTION,
    READING,
    READING_ACTIVITY,
    READING_SLOT,
    UNIT,
    Rejected,
    check_shape,
    exact_record,
)
from feedback import (
    AssessmentMode,
    Exercise,
    LearnerTurn,
    ObservedSubmission,
    Slot,
    Submission,
    normalize,
    recall_prompt,
)
from routing import INTENTS, Context, Intent, SessionRef, action, route_turn

MAX_ACTIONS = 64


def native_session(bearer):
    # Only the default lab verifier loads the environment-bound lab gateway.
    from gateway import AUTH_URL, ISSUER, authenticate
    if (ISSUER != "http://p03-synthetic.invalid/auth"
            or not re.fullmatch(r"http://127[.]0[.]0[.]1:[0-9]{1,5}", AUTH_URL)
            or not isinstance(bearer, str) or len(bearer) > 8192 or not authenticate("Bearer " + bearer)):
        raise ValueError("native authentication failed")
    encoded = bearer.split(".")[1]
    doc = json.loads(base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)))
    if "client_id" in doc:
        raise ValueError("native password session required")
    return doc["sub"], doc["session_id"], doc["exp"]


def canonical_uuid(value):
    try:
        if isinstance(value, str) and str(UUID(value)) == value:
            return value
    except ValueError:
        pass
    raise Rejected("EVIDENCE_BINDING_MISMATCH")


def result_only(result):
    # Keep raw P06.2 Pages, source material, notes and transport errors in the trusted adapter.
    fields = {"version", "intent", "status", "stage", "proposal", "attempted_count", "grading",
              "unavailable_dimensions", "official_band", "estimated_band", "verified_accuracy"}
    return {key: result[key] for key in fields & result.keys()}


class Ingress:
    def __init__(self, installation, session, bearer, authority, catalog, reader, corpus, *, session_verifier=None):
        self._installation = canonical_uuid(installation)
        self._session = canonical_uuid(session)
        self._bearer = bearer
        # Trusted bootstrap only; model proposal methods cannot choose a verifier.
        self._session_verifier = native_session if session_verifier is None else session_verifier
        self._authority = authority
        self._catalog = catalog
        self._reader = reader
        self._corpus = corpus
        self._lock = RLock()
        self._opened = False
        self._skill = "vocabulary"
        self._exercise = None
        self._exercise_id = None
        self._source = None
        self._answered = False
        self._mode = None
        self._intro = None
        self._presentation = None
        self._recall_exposed = False
        # Preserve retry identities only for the bounded lifetime of the trusted local interaction.
        self._retry_key = token_bytes(32)
        self._actions = {}
        self._captures = {}
        self._deferred = {}
        self._latest = None
        self._connection = self._login()

    def _login(self):
        try:
            owner, auth_session, expiry = self._session_verifier(self._bearer)
            if type(expiry) is not int or expiry <= datetime.now(UTC).timestamp():
                raise ValueError
            return (self._installation, canonical_uuid(owner), self._session, canonical_uuid(auth_session), expiry)
        except (KeyError, OSError, TypeError, ValueError):
            raise Rejected("AUTH_CONTEXT_REQUIRED") from None

    def _live(self):
        if self._login() != self._connection:
            raise Rejected("AUTH_CONTEXT_REQUIRED")
        zone = self._authority("context_v1", self._connection)
        if not isinstance(zone, str):
            raise Rejected("AUTH_CONTEXT_REQUIRED")
        return ZoneInfo(zone)

    def _remember(self, action_id, request):
        if action_id in self._actions:
            saved, answer = self._actions[action_id]
            if request != saved:
                raise Rejected("OBSERVATION_ALREADY_BOUND", "RECONCILE")
            return answer
        if len(self._actions) >= MAX_ACTIONS:
            raise Rejected("EVIDENCE_UNAVAILABLE", "PENDING")
        return None

    def _capture(self, kind, action_id, zone, *, response=None):
        instant = datetime.now(UTC)
        local = instant.astimezone(zone)
        metadata = {
            "version": "p06-3-observation-v1", "installation_id": self._installation,
            "owner_id": self._connection[1], "session_id": self._session, "auth_session_id": self._connection[3],
            "observation_id": action_id, "exercise_id": (
                self._exercise_id if kind == "submit" else self._presentation
                if kind in {"introduce", "encounter"} else str(uuid4())
            ),
            "client": "p06-3-local-fixture", "action": kind, "mode": self._mode if kind == "submit" else "teaching",
            "activity_ref": (READING_ACTIVITY if self._mode == "qualitative" else ACTIVITY)
            if kind == "submit" else UNIT if kind in {"open", "activity"} else ITEM,
            "medium": "text", "source": self._source if kind == "submit" else self._catalog.source,
            "observed_at": instant.isoformat().replace("+00:00", "Z"), "local_date": local.date().isoformat(),
            "timezone": zone.key, "utc_offset_seconds": int(local.utcoffset().total_seconds()),
        }
        capture = {"observation": metadata}
        if response is not None:
            capture["response"] = response
        check_shape("capture", capture)
        self._captures[action_id] = (capture, self._intro)
        return {"status": "OBSERVED", "observation": metadata.copy() | {"source": dict(metadata["source"])}}

    def _begin(self, kind, introduction):
        intro = self._authority("evidence_v1", self._connection + (canonical_uuid(introduction),))
        if (not intro or intro["scope"] != "LEXICAL_INTRODUCTION" or intro["eligible"] is not True
                or intro["observation"]["session_id"] == self._session
                or intro["event"]["source"] != self._catalog.source):
            raise Rejected("INTRODUCTION_REQUIRED")
        slot = Slot(ITEM, target=self._catalog.expression, taught=True, number=QUESTION)
        mode = "assisted" if kind == "hinted_recall" else "independent"
        if self._recall_exposed:
            raise Rejected("INDEPENDENCE_UNVERIFIED", "PENDING")
        cue = self._catalog.prompt
        if mode == "assisted":
            cue += f" The target starts with {self._catalog.expression[0]}."
        result = recall_prompt(slot, cue, private_projection=True)
        if result["status"] != "AWAITING_RESPONSE":
            raise Rejected("INDEPENDENCE_UNVERIFIED", "PENDING")
        if mode == "assisted":
            self._recall_exposed = True
        self._exercise = Exercise(ITEM, "vocabulary", (slot,), private_projection=True, recall=True)
        self._skill = "vocabulary"
        self._source = self._catalog.source
        self._exercise_id = str(uuid4())
        self._presentation = None
        self._mode = mode
        self._intro = introduction
        self._answered = False
        return {**result, "exercise_id": self._exercise_id}

    def learner_action(self, action_id, kind, *, text="", exercise_id=None, introduction=None):
        """Called by the separate native learner channel with its stable action ID."""
        with self._lock:
            zone = self._live()
            canonical_uuid(action_id)
            try:
                bounded_text = isinstance(text, str) and "\0" not in text and len(text.encode("utf-8")) <= 1000
            except UnicodeError:
                bounded_text = False
            if (not isinstance(kind, str) or not bounded_text
                    or (kind not in {"message", "submit"} and text)
                    or (kind not in {"encounter", "begin_recall", "hinted_recall"} and introduction is not None)
                    or (kind not in {"leave", "submit", "introduce", "encounter"} and exercise_id is not None)):
                raise Rejected("EVIDENCE_BINDING_MISMATCH")
            request = hmac.digest(self._retry_key, wire((kind, text, exercise_id, introduction)), "sha256")
            prior = self._remember(action_id, request)
            if prior is not None:
                # A retry never replaces the latest turn or resurrects an earlier exercise.
                if ((kind == "present" and prior["exercise_id"] != self._presentation)
                        or (kind in {"begin_recall", "hinted_recall", "begin_reading"}
                            and prior["exercise_id"] != self._exercise_id)):
                    raise Rejected("EVIDENCE_BINDING_MISMATCH")
                return json.loads(wire(prior))
            if kind == "open" and not self._opened:
                response = self._capture(kind, action_id, zone)
                self._opened = True
            elif not self._opened:
                raise Rejected("AUTH_CONTEXT_REQUIRED")
            elif kind == "message":
                self._latest = (LearnerTurn(text, self._exercise), None)
                command = action(normalize(text))
                if (self._exercise is not None and command is not None
                        and command.name != "CONFIGURE_AUTO_SAVE"
                        and command.scope.get("session_id", self._session) == self._session
                        and command.scope.get("skill", self._skill) == self._skill):
                    self._deferred[action_id] = {"action": command.name, "session_id": self._session,
                                                 "action_id": action_id} | command.scope
                response = {"status": "LEARNER_TURN_CAPTURED"}
            elif kind == "submit" and self._exercise is not None and self._exercise_id == exercise_id:
                if self._answered:
                    raise Rejected("OBSERVATION_ALREADY_BOUND", "RECONCILE")
                if not normalize(text):
                    raise Rejected("OBSERVATION_REQUIRED")
                response = self._capture(kind, action_id, zone, response=text)
                turn = LearnerTurn("", self._exercise)
                submitted = Submission(self._exercise.source, {self._exercise.slots[0].id: text},
                                       "assisted" if self._mode == "assisted" else "actual_user",
                                       self._mode == "independent")
                self._latest = (turn, ObservedSubmission(turn, submitted))
                self._answered = True
                # If the target itself was used, another independent try in this interaction could be echo.
                target = re.escape(normalize(self._catalog.expression))
                if re.search(rf"(?<!\w){target}(?!\w)", normalize(text)):
                    self._recall_exposed = True
            elif kind == "leave" and self._exercise is not None and self._exercise_id == exercise_id:
                self._exercise = self._exercise_id = self._source = self._mode = self._intro = self._latest = None
                response = {"status": "EXERCISE_LEFT", "deferred_actions": len(self._deferred)}
            elif self._exercise is not None:
                raise Rejected("EVIDENCE_BINDING_MISMATCH")
            elif kind in {"begin_recall", "hinted_recall"}:
                response = self._begin(kind, introduction)
                self._latest = None
            elif kind == "begin_reading":
                self._source, prompt = self._catalog.reading_prompt()
                self._skill = "reading"
                self._exercise = Exercise(READING, "reading", (Slot(READING_SLOT, number=1),),
                                          task_evidence=True, private_projection=True)
                self._exercise_id, self._mode = str(uuid4()), "qualitative"
                self._presentation = None
                self._latest, self._answered = None, False
                response = {"status": "AWAITING_RESPONSE", "exercise_id": self._exercise_id, "prompt": prompt}
            elif kind == "present":
                self._presentation = str(uuid4())
                self._recall_exposed = True
                self._latest = None
                response = {"status": "TEACHING_PRESENTED", "exercise_id": self._presentation,
                            "item": {"expression": self._catalog.expression,
                                     "meaning_vi": self._catalog.introduction["meaning_vi"]}}
            elif kind in {"introduce", "encounter"} and self._presentation is not None and exercise_id == self._presentation:
                if kind == "encounter":
                    link = self._authority("evidence_v1", self._connection + (canonical_uuid(introduction),))
                    if not link or link["scope"] != "LEXICAL_INTRODUCTION" or link["event"]["source"] != self._catalog.source:
                        raise Rejected("INTRODUCTION_REQUIRED")
                    self._intro = introduction
                response = self._capture(kind, action_id, zone)
                self._intro = self._latest = self._presentation = None
            elif kind == "activity":
                response = self._capture(kind, action_id, zone)
            else:
                raise Rejected("EVIDENCE_BINDING_MISMATCH")
            self._actions[action_id] = (request, response)
            return json.loads(wire(response))

    def route(self, candidate=None):
        """Model proposals carry intent only. Turn, context, source and observations come from ingress."""
        with self._lock:
            try:
                zone = self._live()
                if candidate is not None and (
                    not isinstance(candidate, dict) or candidate.keys() - {"name", "scope"}
                    or not isinstance(candidate.get("name"), str) or candidate["name"] not in INTENTS
                    or not isinstance(candidate.get("scope", {}), dict)
                    or len(wire(candidate)) > MAX_DOCUMENT
                ):
                    raise Rejected("INVALID_PROPOSAL")
                if not self._latest:
                    return {"status": "ASSESSMENT_CONTEXT_REQUIRED"}
                turn, response = self._latest
                intent = Intent(candidate["name"], candidate.get("scope", {})) if candidate else None
                now = datetime.now(UTC)
                context = Context(
                    current=SessionRef(self._session, self._skill),
                    assessment=self._exercise or AssessmentMode.CLEAR, now=now,
                    local_date=now.astimezone(zone).date().isoformat(),
                )
                return result_only(route_turn(turn, self._reader, self._corpus, proposal=intent,
                                              context=context, submission=response))
            except Rejected as error:
                return error.result
            except Exception:  # noqa: BLE001 - transport, schema and source failures can contain private data
                return {"status": "UNAVAILABLE", "reason": "EVIDENCE_UNAVAILABLE"}

    def validate(self, observation_id, proposal):
        """Trusted adapter selects the observation. The model supplies the event proposal only."""
        with self._lock:
            try:
                self._live()
                canonical_uuid(observation_id)
                if observation_id not in self._captures:
                    raise Rejected("OBSERVATION_REQUIRED")
                captured, intro = self._captures[observation_id]
                record = exact_record(self._catalog, captured, proposal, intro)
                result = self._authority("attest_v1", self._connection + (record,))
                check_shape("result", result)
                return result
            except Rejected as error:
                return error.result
            except Exception:  # noqa: BLE001 - fail closed without logging or returning evidence
                return {"status": "PENDING", "code": "EVIDENCE_UNAVAILABLE"}

    def pending_actions(self):
        """Private handoff to a later consent authority. Reading it performs no retrieval or transition."""
        with self._lock:
            self._live()
            return tuple(record.copy() for record in self._deferred.values())
