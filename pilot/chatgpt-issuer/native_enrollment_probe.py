"""Private read-only enrollment qualification; no P065 or write request."""
import getpass
import sys
from pathlib import Path
from uuid import uuid4
from native_auth import Denied, HostedNativeSession, OWNER
from native_bootstrap import RESOURCE, CLIENT, pinned_driver
from native_transport import NativeTransport, RestrictedConnection, INGRESS, SAVE, SESSION_POOLER, AUTHORITY

INSTALLATION = "35a55b55-ab3e-4e32-a375-843ea602bdae"
SESSION = "c1ced769-165e-49c4-89fd-3390ef970153"


def require(condition, label):
    if not condition:
        raise Denied(label)


def denied(call, label):
    try:
        call()
    except Denied as exc:
        require(str(exc) == label, "R04_UNEXPECTED_DENIAL")
    else:
        raise Denied("R04_EXPECTED_DENIAL_MISSING")


def server_snapshot_denied(call):
    # P064 catches insufficient_privilege itself, returning precisely this
    # data-free JSON envelope. A transport exception is not this contract.
    result = call()
    require(type(result) is dict and result == {"status": "DENIED"},
            "R04_EXPECTED_SERVER_DENIAL_MISSING")
    print("PASS exact server response: DENIED (no data)")



def qualify(auth, ingress, save):
    bearer = auth._token
    owner, auth_id, expiry = auth.verify(bearer)
    require(owner == OWNER and auth.profile() == 0, "R04_FRESH_OWNER_REQUIRED")
    transport = NativeTransport(session=auth, bearer=bearer, installation=INSTALLATION,
                                resource=RESOURCE, client=CLIENT, ingress=ingress, save=save,
                                learning_session=SESSION)
    args = (INSTALLATION, owner, SESSION, auth_id, expiry)
    scope = transport._scope()
    require(transport.authority("context_v1", args) == "Asia/Ho_Chi_Minh", "R04_CONTEXT_MISMATCH")
    require(transport.authority("evidence_v1", args + (str(uuid4()),)) is None, "R04_EVIDENCE_NOT_EMPTY")
    snap = transport.consent(scope, "snapshot", {"session_id": SESSION})
    require(snap.get("status") == "OK" and snap.get("owner_revision") == 0
            and snap.get("checkpoint") is None and snap.get("observations") == []
            and snap.get("auto_save") is False and snap.get("consent_version") == 0
            and snap.get("incomplete") is False, "R04_SNAPSHOT_MISMATCH")
    print("PASS exact enrollment: ingress context and empty save snapshot")
    wrong_install, wrong_session = str(uuid4()), str(uuid4())
    require(ingress._run(AUTHORITY["context_v1"],
                        (wrong_install, owner, SESSION, auth_id, expiry)) is None,
            "R04_DB_WRONG_INSTALLATION_NOT_DENIED")
    require(ingress._run(AUTHORITY["context_v1"],
                        (INSTALLATION, owner, wrong_session, auth_id, expiry)) is None,
            "R04_DB_WRONG_SESSION_NOT_DENIED")
    print("PASS ingress server rejects incorrect installation and session")
    other = NativeTransport(session=auth, bearer=bearer, installation=wrong_install,
                            resource=RESOURCE, client=CLIENT, ingress=ingress, save=save,
                            learning_session=SESSION)
    server_snapshot_denied(lambda: other.consent(other._scope(), "snapshot", {"session_id": SESSION}))
    print("PASS save server rejects incorrect installation")
    # P064 owner-level snapshot is not a session enrollment boundary.
    denied(lambda: transport.consent(scope, "snapshot", {"session_id": wrong_session}),
           "NATIVE_SCOPE_DENIED")
    print("PASS save transport rejects incorrect session")
    require(transport.consent(scope, "snapshot", {"session_id": SESSION}) == snap,
            "R04_SNAPSHOT_CHANGED")
    require(auth.profile() == 0, "R04_REVISION_CHANGED")


def main():
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        raise Denied("PRIVATE_TERMINAL_REQUIRED")
    if input("Synthetic enrollment read-only test. Type PILOT: ") != "PILOT":
        raise Denied("CANCELLED")
    auth = HostedNativeSession(getpass.getpass("Supabase publishable key: "))
    try:
        auth.open(getpass.getpass("Synthetic Supabase Auth password: "))
        driver = pinned_driver()
        ca = Path.home() / ".config/just-ielts/certs/supabase-root.crt"
        ingress = RestrictedConnection(INGRESS, getpass.getpass("Ingress DB password: "), ca,
                                       connect=driver, mode=SESSION_POOLER)
        save = RestrictedConnection(SAVE, getpass.getpass("Save DB password: "), ca,
                                     connect=driver, mode=SESSION_POOLER)
        qualify(auth, ingress, save)
        require(auth.close(prove_revocation=True), "LOGOUT_UNCONFIRMED")
        print("PASS native logout and original bearer denied")
        print("RESULT R04_NATIVE_ENROLLMENT_PASS")
    finally:
        auth.close()


if __name__ == "__main__":
    try:
        main()
    except (Exception, KeyboardInterrupt) as exc:
        print("FAIL", str(exc) if type(exc) is Denied else type(exc).__name__, file=sys.stderr)
        sys.exit(1)
