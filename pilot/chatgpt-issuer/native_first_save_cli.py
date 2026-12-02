#!/usr/bin/env python3.12
"""Private learner and independently authenticated operator terminals for A07."""
import argparse
import getpass
import json
import os
import stat
import sys
import time
import warnings
from pathlib import Path

from native_auth import Denied, HostedNativeSession, OWNER
from native_bootstrap import PILOT_INSTALLATION, PILOT_SESSION, hosted_first_save, pinned_driver
from native_transport import DIRECT, OPERATOR, SESSION_POOLER, RestrictedConnection
from operator_approval import MAX_BYTES, canonical, prepare, review, uuid_text

INSERT_APPROVAL = """insert into ielts_r04_approval.approvals
 (approval_id, grant_id, scope, request_body, approved_revision, expires_at)
 values (%s::uuid, %s::uuid, %s::jsonb, %s::jsonb, %s, statement_timestamp() + interval '4 minutes')
 returning true"""


def store_approval(connection, scope, body, revision):
    if type(connection) is not RestrictedConnection or connection._role != OPERATOR:
        raise Denied("R04_OPERATOR_CONNECTION_REQUIRED")
    parameters = (body["confirmation"]["id"], body["grant_id"],
                  canonical(scope).decode(), canonical(body).decode(), revision)
    if connection._run(INSERT_APPROVAL, parameters) is not True:
        raise Denied("R04_APPROVAL_OUTCOME_UNKNOWN")


def handoff(path, scope, body):
    document, digest, _ = prepare(scope, body)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as file:
        file.write(canonical(document))
    print(f"Request digest: {digest}")
    print("Send the private request file to the independent operator.")
    print("Type STORED after operator confirmation, or DECLINE.", flush=True)
    return sys.stdin.readline(16) == "STORED\n"


def load_request(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as file:
        info = os.fstat(file.fileno())
        if (not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o600
                or info.st_uid != os.getuid()):
            raise Denied("R04_PRIVATE_REQUEST_FILE_REQUIRED")
        raw = file.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise Denied("R04_REQUEST_TOO_LARGE")
    data = json.loads(raw)
    if type(data) is not dict or set(data) != {"scope", "body"}:
        raise Denied("R04_REQUEST_INVALID")
    document, _, revision = prepare(data["scope"], data["body"])
    return document["scope"], document["body"], revision


def operator(path, rootcert, mode, *, continuation=False):
    from evidence import Catalog
    from native_first_save import exact_first_manifest
    from planning import HOSTED_LIFECYCLE

    scope, body, revision = load_request(path)
    manifest = body["manifest"]
    events = manifest.get("required_event_ids")
    catalog = Catalog()
    if scope["jwt_expiry"] <= time.time():
        raise Denied("R04_REQUEST_EXPIRED")
    if continuation:
        from native_continuation import checked_request
        checked_request(scope, body, catalog=catalog, owner=OWNER,
                        installation=PILOT_INSTALLATION, session=PILOT_SESSION)
    else:
        if (revision != 0 or type(events) is not list
                or len(events) != 2 or uuid_text(events[0]) == uuid_text(events[1])
                or not {"expected_activity_revision", "expected_activity_digest"} <= body.keys()
                or not exact_first_manifest(manifest, owner=OWNER, installation=PILOT_INSTALLATION,
                    resource=scope["resource"], session=PILOT_SESSION, opening_id=events[0],
                    introduction_id=events[1], introduction=catalog.introduction,
                    lifecycle_policy=HOSTED_LIFECYCLE)):
            raise Denied("R04_FIRST_SAVE_SCOPE_DENIED")
    connection = RestrictedConnection(OPERATOR, getpass.getpass("Independent operator DB password: "),
                                      rootcert, connect=pinned_driver(), mode=mode)
    if not review(scope, body, sys.stdin, sys.stdout,
                  lambda *args: store_approval(connection, *args)):
        raise Denied("R04_OPERATOR_DECLINED")
    print("RESULT R04_OPERATOR_APPROVAL_STORED")


def learner(path, rootcert, mode, recovery=None):
    if os.path.lexists(path):
        raise Denied("R04_REQUEST_PATH_IN_USE")
    auth = HostedNativeSession(getpass.getpass("Supabase publishable key: "))
    try:
        auth.open(getpass.getpass("Synthetic Supabase Auth password: "))
        result = hosted_first_save(auth, rootcert=rootcert, mode=mode,
                    ingress_password=getpass.getpass("Ingress DB password: "),
                    save_password=getpass.getpass("Save DB password: "),
                    learner_input=sys.stdin, private_output=sys.stdout,
                    recovery=recovery,
                    independent_approval=lambda scope, body: handoff(path, scope, body))
        if result.get("status") != "FIRST_SAVE_VERIFIED" or result.get("revision") != 2:
            print("STOP R04_FIRST_SAVE_UNVERIFIED. Preserve the request and reconcile before any retry.")
            return 1
        opening, introduction = (uuid_text(event) for event in result["event_ids"])
        print(f"PASS P05 SESSION_OPENED receipt {opening} revision=1")
        print(f"PASS P05 ITEM_INTRODUCED receipt {introduction} revision=2")
        print("RESULT R04_HOSTED_FIRST_SAVE_VERIFIED revision=2")
        return 0
    finally:
        try:
            auth.close()
        except Denied:
            print("R04_NATIVE_LOGOUT_UNCONFIRMED", file=sys.stderr)


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("terminal", choices=("learner", "operator"))
    args.add_argument("request", type=Path)
    args.add_argument("--continuation", action="store_true", help="Review the revision-2 Cloud pilot continuation")
    args.add_argument("--recover-from", type=Path, help="Original private A07 request file (learner only)")
    args.add_argument("--mode", choices=(DIRECT, SESSION_POOLER), default=SESSION_POOLER)
    args.add_argument("--rootcert", type=Path, default=Path.home() / ".config/just-ielts/certs/supabase-root.crt")
    options = args.parse_args()
    if not all(stream.isatty() for stream in (sys.stdin, sys.stdout, sys.stderr)):
        raise Denied("PRIVATE_TERMINAL_REQUIRED")
    warnings.filterwarnings("error", category=getpass.GetPassWarning)
    if input("Isolated synthetic pilot only. Type PILOT: ") != "PILOT":
        raise Denied("CANCELLED")
    if options.terminal == "operator":
        if options.recover_from is not None:
            raise Denied("R04_RECOVERY_LEARNER_ONLY")
        return operator(options.request, options.rootcert, options.mode, continuation=options.continuation)
    if options.continuation:
        raise Denied("R04_CONTINUATION_OPERATOR_ONLY")
    recovery = load_request(options.recover_from) if options.recover_from is not None else None
    return learner(options.request, options.rootcert, options.mode, recovery)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (Exception, KeyboardInterrupt) as exc:
        print("STOP", str(exc) if type(exc) is Denied else "R04_TERMINAL_OUTCOME_UNVERIFIED", file=sys.stderr)
        sys.exit(1)
