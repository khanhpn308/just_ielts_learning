"""DSE-02 private, read-only Cloud -> existing native transport preflight.

The default worker only qualifies read transport. Continuation subcommands
accept server-owned input over the issuer's private pipe.
"""
import json
import os
import sys

from native_auth import Denied, HostedNativeSession, OWNER
from native_bootstrap import CLIENT, RESOURCE, PILOT_INSTALLATION, PILOT_SESSION, pinned_driver
from native_transport import NativeTransport, RestrictedConnection, INGRESS, SAVE, SESSION_POOLER, canonical_uuid
from pinned_catalog import create_catalog

MAX_INPUT = 131072


class BorrowedNativeSession(HostedNativeSession):
    """Online revalidation of an existing issuer-owned password session."""
    def __init__(self, key, native, **kwargs):
        super().__init__(key, **kwargs)
        if type(native) is not dict or set(native) != {"token", "session", "exp"}:
            raise Denied("CLOUD_NATIVE_BINDING_DENIED")
        expected = (OWNER, canonical_uuid(native["session"]), native["exp"])
        if type(expected[2]) is not int:
            raise Denied("CLOUD_NATIVE_BINDING_DENIED")
        self._token = native["token"]
        try:
            if self.verify(self._token) != expected:
                raise Denied("CLOUD_NATIVE_BINDING_DENIED")
            self._binding = expected
        except Exception:
            self.detach()
            raise

    def open(self, password):
        raise Denied("CLOUD_BORROWED_LOGIN_DENIED")

    def detach(self):
        self._token = None
        self._binding = None
        self._closed = True

    def close(self, *, prove_revocation=False):
        # Issuer owns the shared session. Do not revoke it from a worker.
        self.detach()
        if prove_revocation:
            raise Denied("CLOUD_BORROWED_LOGOUT_DENIED")
        return False


def preflight(auth, ingress, save):
    """Validate actual P05 revision, ingress context and P064 read snapshot."""
    revision = auth.profile()
    transport = make_transport(auth, ingress, save)
    scope = transport._scope()
    args = (PILOT_INSTALLATION, scope["owner_id"], PILOT_SESSION,
            scope["auth_session_id"], scope["jwt_expiry"])
    if transport.authority("context_v1", args) != "Asia/Ho_Chi_Minh":
        raise Denied("CLOUD_NATIVE_CONTEXT_DENIED")
    snapshot = transport.consent(scope, "snapshot", {"session_id": PILOT_SESSION})
    if (type(snapshot) is not dict or snapshot.get("status") != "OK"
            or type(snapshot.get("owner_revision")) is not int
            or snapshot["owner_revision"] != revision
            or snapshot.get("auto_save") is not False
            or auth.profile() != revision):
        raise Denied("CLOUD_NATIVE_SNAPSHOT_UNVERIFIED")
    return {"status": "OK", "revision": revision, "write_authorized": False}


def make_transport(auth, ingress, save):
    return NativeTransport(session=auth, bearer=auth._token,
                                installation=PILOT_INSTALLATION, resource=RESOURCE,
                                client=CLIENT, ingress=ingress, save=save,
                                learning_session=PILOT_SESSION)


def main():
    if os.environ.get("IELTS_ENABLE_DSE_PREFLIGHT") != "1":
        raise Denied("CLOUD_DSE_PREFLIGHT_DISABLED")
    raw = sys.stdin.buffer.read(MAX_INPUT + 1)
    if len(raw) > MAX_INPUT:
        raise Denied("CLOUD_NATIVE_INPUT_LIMIT")
    native = json.loads(raw)
    catalog = create_catalog("/app/cloud-catalog")
    operation = sys.argv[1] if len(sys.argv) == 2 else "preflight"
    payload = None
    if operation != "preflight":
        if os.environ.get("IELTS_ENABLE_DSE_SAVE") != "1":
            raise Denied("CLOUD_DSE_SAVE_DISABLED")
        native, payload = native["native"], native["payload"]
    auth = BorrowedNativeSession(os.environ["IELTS_HOSTED_KEY"], native)
    try:
        connect = pinned_driver()
        ca = os.environ["IELTS_DSE_CA_FILE"]
        ingress = RestrictedConnection(INGRESS, os.environ["IELTS_DSE_INGRESS_PASSWORD"],
                                       ca, connect=connect, mode=SESSION_POOLER)
        save = RestrictedConnection(SAVE, os.environ["IELTS_DSE_SAVE_PASSWORD"],
                                    ca, connect=connect, mode=SESSION_POOLER)
        if operation == "preflight":
            result = preflight(auth, ingress, save)
        elif operation == "display":
            result = {"expression": catalog.expression, "meaning_vi": catalog.introduction["meaning_vi"]}
        else:
            from continuation import continuation
            result = continuation(operation, payload, auth, make_transport(auth, ingress, save), catalog)
        print(json.dumps(result, separators=(",", ":")))
    finally:
        auth.detach()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # No SQL details, native token, env value, source content or traceback.
        print("CLOUD_NATIVE_PREFLIGHT_DENIED", file=sys.stderr)
        sys.exit(1)
