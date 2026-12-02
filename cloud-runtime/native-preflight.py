"""DSE-02 private, read-only Cloud -> existing native transport preflight.

The default worker only qualifies read transport. Continuation subcommands
accept server-owned input over the issuer's private pipe.
"""
import json
import os
import sys

from native_auth import Denied, HostedNativeSession, OWNER
from native_bootstrap import CLIENT, RESOURCE, PILOT_INSTALLATION, PILOT_SESSION, pinned_driver
from native_transport import (AUTHORITY, INGRESS, SAVE, SESSION_POOLER, NativeTransport,
                              RestrictedConnection, canonical_uuid, document)
from pinned_catalog import create_catalog

MAX_INPUT = 131072


from borrowed_native import BorrowedNativeSession


def preflight(auth, ingress, save, *, qualify_boundaries=False):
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
            or snapshot.get("auto_save") is not False):
        raise Denied("CLOUD_NATIVE_SNAPSHOT_UNVERIFIED")
    if qualify_boundaries:
        prove_scope_denials(ingress, save, scope, args)
    if auth.profile() != revision:
        raise Denied("CLOUD_NATIVE_SNAPSHOT_UNVERIFIED")
    return {"status": "OK", "revision": revision, "write_authorized": False}


def prove_scope_denials(ingress, save, scope, context):
    other = "00000000-0000-0000-0000-000000000000"
    for params in ((other, *context[1:]), (*context[:2], other, *context[3:])):
        if ingress._run(AUTHORITY["context_v1"], params) is not None:
            raise Denied("CLOUD_INGRESS_BOUNDARY_UNVERIFIED")
    statement = "select ielts_p064_private.request_v1(%s::jsonb,%s::text,%s::jsonb)"
    for wrong_scope, session in (
        (scope | {"installation_id": other}, PILOT_SESSION),
        (scope | {"client": "invalid-client"}, PILOT_SESSION),
        (scope, other),
    ):
        if save._run(statement, (document(wrong_scope), "snapshot",
                                document({"session_id": session}))) != {"status": "DENIED"}:
            raise Denied("CLOUD_SAVE_BOUNDARY_UNVERIFIED")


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
            result = preflight(auth, ingress, save, qualify_boundaries=True)
        elif operation == "display":
            result = {"expression": catalog.expression, "meaning_vi": catalog.introduction["meaning_vi"]}
        elif operation in {"exercise_open", "exercise_preview"}:
            from study_save import exercise_open, exercise_preview
            transport = make_transport(auth, ingress, save)
            try:
                if operation == "exercise_open":
                    if payload != {}:
                        raise ValueError("STUDY_EXERCISE_SCOPE_DENIED")
                    result = exercise_open(auth, transport, catalog)
                else:
                    if set(payload) != {"exercise_id", "review_id", "revision", "response", "mode"}:
                        raise ValueError("STUDY_EXERCISE_SCOPE_DENIED")
                    result = exercise_preview(payload, auth, transport, catalog)
            except ValueError as exc:
                code = str(exc)
                if not code.startswith("STUDY_") or not code.isascii() or not code.replace("_", "").isalnum() or len(code)>80:
                    code = "STUDY_EXERCISE_UNAVAILABLE"
                result = {"status": "PENDING", "code": code, "write_performed": False}
        elif operation == "study_recovery":
            from study_save import recover_study
            if payload != {}:
                raise Denied("CLOUD_STUDY_RECOVERY_SCOPE_DENIED")
            result = recover_study(auth, make_transport(auth, ingress, save))
        elif operation in {"study_preview", "study_confirm", "study_status"}:
            from study_catalog import StudyCatalog
            from study_save import study_save
            try:
                result = study_save(operation, payload, auth, make_transport(auth, ingress, save), StudyCatalog("/app/cloud-catalog"))
            except ValueError as exc:
                # Only stable internal codes, never raw exception text or input.
                code = str(exc)
                if not (code.startswith("STUDY_") or code == "UNRESOLVED_EVIDENCE") or not code.isascii() or not code.replace("_", "").isalnum() or len(code) > 80:
                    raise
                result = {"status": "PENDING", "code": code}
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
