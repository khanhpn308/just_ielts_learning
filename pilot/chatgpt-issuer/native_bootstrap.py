"""R04.3B qualification-only composition. No public entry point or write activation.

Invoke from a trusted operator process with the pinned engine on PYTHONPATH.
The private bridge is for controlled qualification, never a model tool.
Only read operations cross the qualification boundary, even if approval is attempted.
"""
from importlib.metadata import version
from native_auth import Denied, HostedNativeSession
from native_transport import NativeTransport, RestrictedConnection, INGRESS, SAVE, DIRECT, canonical_uuid

DRIVER_VERSION = "3.3.9"
RESOURCE = "urn:ielts:r04:hosted-pilot"
CLIENT = "r04-native-qualification-v1"
READ_AUTHORITY = frozenset({"context_v1", "evidence_v1"})
READ_CONSENT = frozenset({"candidates", "snapshot"})
READ_DURABLE = frozenset({"snapshot", "receipt", "list", "read"})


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
