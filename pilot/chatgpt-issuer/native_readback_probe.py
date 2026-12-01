"""Private, read-only, empty synthetic Cloud qualification. Never an MCP tool.

Only fixed pilot credentials entered locally. No database login, enrollment,
learning events or approved-manifest fabrication. Probe receipt uses a fresh
UUID solely for the missing-receipt negative/readability check.
"""
import getpass
import sys
from uuid import uuid4
from native_auth import Denied, HostedNativeSession
from native_bootstrap import read_transport
from native_readback import PrivateReadback


def qualify_empty(auth, entry_key):
    session, missing_event = str(uuid4()), str(uuid4())
    adapter = PrivateReadback(auth, session, entry_key)
    pages = [
        adapter.call("get_my_profile", {}),
        adapter.call("get_session_summary", {"filters": {"session_id": session}}),
        adapter.call("get_item_state", {"filters": {"entry_keys": [entry_key]}}),
        read_transport(auth, "get_event_receipt", {"filters": {"event_id": missing_event}}),
    ]
    operations = ("get_my_profile", "get_session_summary", "get_item_state", "get_event_receipt")
    for page, operation in zip(pages, operations, strict=True):
        if (page.get("status") != "OK" or page.get("operation") != operation
                or page.get("revision") != 0 or page.get("timezone") != "Asia/Ho_Chi_Minh"
                or page.get("has_more") is not False):
            raise Denied("R04_READBACK_SNAPSHOT_REJECTED")
    profile, session_page, item_page, receipt = [page["records"] for page in pages]
    if (len(profile) != 1 or profile[0]["revision"] != 0
            or session_page != [] or receipt != [] or len(item_page) != 1
            or item_page[0].get("entry_key") != entry_key
            or item_page[0].get("found") is not False):
        raise Denied("R04_READBACK_NOT_EMPTY")
    return operations


def main():
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        raise Denied("PRIVATE_TERMINAL_REQUIRED")
    if input("Isolated synthetic read-only test. Type PILOT: ") != "PILOT":
        raise Denied("CANCELLED")
    from evidence import Catalog
    catalog = Catalog()
    auth = HostedNativeSession(getpass.getpass("Supabase publishable key: "))
    try:
        auth.open(getpass.getpass("Synthetic Supabase Auth password: "))
        if auth.profile() != 0:
            raise Denied("R04_READBACK_NOT_EMPTY")
        for operation in qualify_empty(auth, catalog.key):
            print("PASS", operation, "revision=0")
        if not auth.close(prove_revocation=True):
            raise Denied("LOGOUT_UNCONFIRMED")
        print("PASS native Auth logout and original bearer denied")
        print("RESULT R04_NATIVE_EMPTY_READBACK_PASS")
    finally:
        auth.close()


if __name__ == "__main__":
    try:
        main()
    except (Exception, KeyboardInterrupt) as exc:
        print("FAIL", str(exc) if type(exc) is Denied else type(exc).__name__, file=sys.stderr)
        sys.exit(1)
