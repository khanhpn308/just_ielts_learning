"""Private hosted qualification and independently authorized first-save composition.

Invoke from a trusted operator process with the pinned engine on PYTHONPATH.
The qualification bridge remains read-only. The first-save entry point depends
on the existing released server gate and independently authenticated approval;
it does not provision, activate, or replace either one. Never a model tool.
"""
from importlib.metadata import version
from native_auth import Denied, HostedNativeSession, OWNER
from native_transport import NativeTransport, RestrictedConnection, INGRESS, SAVE, DIRECT, canonical_uuid

DRIVER_VERSION = "3.3.9"
RESOURCE = "urn:ielts:r04:hosted-pilot"
CLIENT = "r04-native-qualification-v1"
READ_AUTHORITY = frozenset({"context_v1", "evidence_v1"})
READ_CONSENT = frozenset({"candidates", "snapshot"})
READ_DURABLE = frozenset({"snapshot", "receipt", "list", "read"})
PILOT_INSTALLATION = "35a55b55-ab3e-4e32-a375-843ea602bdae"
PILOT_SESSION = "c1ced769-165e-49c4-89fd-3390ef970153"
FIRST_SAVE_DURABLE = READ_DURABLE | frozenset({"activity", "present_activity", "reject_activity",
                                              "observe", "uncertain", "authorize", "execute"})


def pinned_driver():
    import psycopg
    if (version("psycopg") != DRIVER_VERSION or version("psycopg-binary") != DRIVER_VERSION
            or psycopg.pq.__impl__ != "binary"):
        raise Denied("NATIVE_DRIVER_VERSION_DENIED")
    return psycopg.connect


def read_transport(auth, operation, arguments):
    from contract import request_for, validate_result
    request = request_for(operation, arguments)
    if request is None:
        auth.profile()  # genuine authenticated P05 read, not a fabricated health response
        return {"status": "ok"}
    result = auth._retrieve(request)
    validate_result(request, result)
    return result


def _read_only(call, operations, *, authority=False):
    def guarded(*args):
        operation = args[0] if authority else args[1]
        if operation not in operations:
            raise Denied("R04_QUALIFICATION_WRITE_DISABLED")
        return call(*args)
    return guarded


def _compose(auth, transport, learning_session, *, catalog, corpus, opening_checkpoint):
    from bridge import NativeBridge
    from planning import HOSTED_LIFECYCLE
    from retrieval import Reader
    from submission import DurableIngress, Submission

    verifier = transport.verify
    bearer = auth._token  # trusted bootstrap only; never return or log the token
    verifier(bearer)
    durable = Submission(transport._installation, RESOURCE, CLIENT, bearer,
                         _read_only(transport.durable, READ_DURABLE), session_verifier=verifier)
    ingress = DurableIngress(transport._installation, learning_session, bearer,
                             _read_only(transport.authority, READ_AUTHORITY, authority=True),
                             catalog, Reader(lambda op, args: read_transport(auth, op, args)), corpus,
                             resource=RESOURCE, client=CLIENT,
                             request=_read_only(transport.consent, READ_CONSENT),
                             opening_checkpoint=opening_checkpoint, lifecycle_policy=HOSTED_LIFECYCLE,
                             submission=durable, session_verifier=verifier)
    return NativeBridge(ingress, learning_session)


def qualification_bridge(auth, *, installation, learning_session, rootcert,
                         ingress_password, save_password, mode=DIRECT):
    """Explicitly read-only hosted candidate; never provision logins or enrollments."""
    from corpus import Corpus
    from evidence import Catalog, ROOT, PIN, ITEM

    if type(auth) is not HostedNativeSession:
        raise Denied("NATIVE_SESSION_REQUIRED")
    auth.profile()
    learning_session = canonical_uuid(learning_session)
    connect = pinned_driver()
    transport = NativeTransport(session=auth, bearer=auth._token, installation=installation,
                                resource=RESOURCE, client=CLIENT,
                                ingress=RestrictedConnection(INGRESS, ingress_password, rootcert, connect=connect, mode=mode),
                                save=RestrictedConnection(SAVE, save_password, rootcert, connect=connect, mode=mode),
                                learning_session=learning_session)
    return _compose(auth, transport, learning_session, catalog=Catalog(),
                    corpus=Corpus(ROOT, PIN, private_projection=True),
                    opening_checkpoint={"skill": "vocabulary", "activity_type": "isolated",
                                        "environment": "local", "current_item": ITEM,
                                        "next_action": "Synthetic qualification only."})


def _first_save_request(transport, independent_approval):
    """Use the existing server-side independent approval claim, never direct issue.

    independent_approval is an already authenticated external operator channel.
    Its positive response alone grants nothing: the unchanged database must
    claim its stored exact approval in the authorization transaction.
    """
    from operator_approval import prepare
    if not callable(independent_approval):
        raise Denied("R04_INDEPENDENT_APPROVAL_REQUIRED")

    def request(scope, operation, body):
        if operation not in FIRST_SAVE_DURABLE:
            raise Denied("R04_FIRST_SAVE_OPERATION_DENIED")
        if operation == "authorize":
            document, _, revision = prepare(scope, body)
            manifest = document["body"]["manifest"]
            if (revision != 0 or manifest.get("required_event_ids") is None
                    or len(manifest["required_event_ids"]) != 2
                    or document["body"]["session_id"] != PILOT_SESSION
                    or document["scope"]["installation_id"] != PILOT_INSTALLATION
                    or document["scope"]["owner_id"] != OWNER
                    or not {"expected_activity_revision", "expected_activity_digest"} <= set(body)):
                raise Denied("R04_FIRST_SAVE_SCOPE_DENIED")
            from copy import deepcopy
            if independent_approval(deepcopy(document["scope"]), deepcopy(document["body"])) is not True:
                return {"status": "REJECTED", "code": "INDEPENDENT_APPROVAL_NOT_RECEIVED"}
            # Forward the frozen request, not a subsequently mutated body.
            scope, body = document["scope"], document["body"]
        return transport.durable(scope, operation, body)
    return request


def hosted_first_save(auth, *, rootcert, ingress_password, save_password,
                      learner_input, private_output, independent_approval, mode=DIRECT,
                      recovery=None):
    """Run only the fixed synthetic first save over released private interfaces.

    The caller provides genuine native Auth, TLS-verified restricted DB logins
    and an independent operator capability that stores approval after its own
    exact review. No privileged credential or approval insertion lives here.
    A blocked or unavailable server is reported, never replaced by admin SQL.
    """
    if type(auth) is not HostedNativeSession or not callable(independent_approval):
        raise Denied("R04_INDEPENDENT_APPROVAL_REQUIRED")
    from corpus import Corpus
    from evidence import Catalog, ROOT, PIN, ITEM
    from bridge import NativeBridge
    from planning import HOSTED_LIFECYCLE
    from retrieval import Reader
    from submission import DurableIngress, Submission
    from native_first_save import first_save
    from native_readback import PrivateReadback

    if auth.profile() != 0:
        return {"status": "REJECTED", "code": "NOT_FRESH_LEARNER"}
    connect = pinned_driver()
    transport = NativeTransport(session=auth, bearer=auth._token, installation=PILOT_INSTALLATION,
                                resource=RESOURCE, client=CLIENT, learning_session=PILOT_SESSION,
                                ingress=RestrictedConnection(INGRESS, ingress_password, rootcert,
                                                             connect=connect, mode=mode),
                                save=RestrictedConnection(SAVE, save_password, rootcert,
                                                          connect=connect, mode=mode))
    # This scoped snapshot may initialize internal session metadata only after
    # server enrollment. It cannot write a learning event or grant consent.
    try:
        snapshot = transport.durable(transport._scope(), "snapshot", {"session_id": PILOT_SESSION})
    except (Denied, OSError):
        return {"status": "PENDING", "code": "HOSTED_DURABLE_WRITER_UNAVAILABLE"}
    if (snapshot.get("status") != "OK" or snapshot.get("owner_revision") != 0
            or snapshot.get("checkpoint") is not None or snapshot.get("auto_save") is not False
            or snapshot.get("pending_activities") != []
            or (recovery is None and snapshot.get("observations") != [])):
        return {"status": "PENDING", "code": "HOSTED_FIRST_SAVE_NOT_READY"}
    catalog = Catalog()
    readback = PrivateReadback(auth, PILOT_SESSION, catalog.key)
    request = _first_save_request(transport, independent_approval)
    durable = Submission(PILOT_INSTALLATION, RESOURCE, CLIENT, auth._token, request,
                         session_verifier=transport.verify)
    if recovery is not None:
        from native_first_save import recover_first_save
        return recover_first_save(durable, readback.reader(), learner_input, private_output,
                                  original=recovery, current=transport._scope(), catalog=catalog,
                                  bind_receipts=readback.bind_receipts)
    ingress = DurableIngress(PILOT_INSTALLATION, PILOT_SESSION, auth._token, transport.authority,
                             catalog, Reader(lambda op, args: read_transport(auth, op, args)),
                             Corpus(ROOT, PIN, private_projection=True), resource=RESOURCE, client=CLIENT,
                             request=_read_only(transport.consent, READ_CONSENT),
                             opening_checkpoint={"skill": "vocabulary", "activity_type": "isolated",
                                                 "environment": "local", "current_item": ITEM,
                                                 "next_action": "Synthetic qualification only."},
                             lifecycle_policy=HOSTED_LIFECYCLE, submission=durable,
                             session_verifier=transport.verify)
    return first_save(NativeBridge(ingress, PILOT_SESSION), readback.reader(), learner_input,
                      private_output, catalog=catalog, owner=OWNER, installation=PILOT_INSTALLATION,
                      resource=RESOURCE, session=PILOT_SESSION, lifecycle_policy=HOSTED_LIFECYCLE,
                      bind_receipts=readback.bind_receipts)
