"""Owner-bound, read-only adapter for the existing P05 recovery contract."""
import json
import os
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from borrowed_native import BorrowedNativeSession
from native_bootstrap import read_transport
from retrieval import Reader, Query, same_snapshot
from session_recovery import Recovery, OPERATIONS

NAMES = frozenset(("resume_learning", "get_due_reviews", "get_learning_history",
                   "get_error_log", "get_study_plan"))

def dispatch(reader, name, now):
    if name not in NAMES:
        raise ValueError("RECOVERY_OPERATION_DENIED")
    if name == "resume_learning":
        state = Recovery(reader, OPERATIONS).restore("Tiếp tục học", now=now)
        return {"source": "supabase_p05", "pilot": True, "operation": name, **state}
    profile = reader.first(Query.build("get_my_profile"))
    today = now.astimezone(ZoneInfo(profile.data["timezone"])).date().isoformat()
    requests = {
        "get_due_reviews": [("due_reviews", "get_due_reviews", {"as_of": today})],
        "get_learning_history": [
            ("sessions", "get_my_sessions", {"status": "all"}),
            ("vocabulary", "list_studied_items", {"kind": "vocabulary"}),
            ("collocations", "list_studied_items", {"kind": "collocation"})],
        "get_error_log": [("errors", "get_open_errors", {})],
        "get_study_plan": [("tracks", "get_learning_roadmap", {"section": "tracks"}),
                           ("topics", "get_learning_roadmap", {"section": "topics"})],
    }
    pages = [(label, reader.first(Query.build(operation, filters, 10)))
             for label, operation, filters in requests[name]]
    same_snapshot([profile, *(page for _, page in pages)])
    return {"status": "OK", "source": "supabase_p05", "pilot": True,
            "operation": name, "revision": profile.data["revision"],
            "timezone": profile.data["timezone"], "profile": profile.data["records"][0],
            "write_performed": False,
            "sections": {label: page.data for label, page in pages},
            "limitations": ["BOUNDED_FIRST_PAGE", "SYNTHETIC_CURRICULUM_SCOPE"]}

def main():
    if len(sys.argv) != 2 or sys.argv[1] not in NAMES:
        raise ValueError("RECOVERY_OPERATION_DENIED")
    raw = sys.stdin.buffer.read(16385)
    if len(raw) > 16384:
        raise ValueError("RECOVERY_INPUT_LIMIT")
    auth = BorrowedNativeSession(os.environ["IELTS_HOSTED_KEY"], json.loads(raw))
    try:
        reader = Reader(lambda op, args: read_transport(auth, op, args))
        result = dispatch(reader, sys.argv[1], datetime.now(timezone.utc))
        data = json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode()
        if len(data) > 131072:
            raise ValueError("RECOVERY_OUTPUT_LIMIT")
        sys.stdout.buffer.write(data)
    finally:
        auth.detach()

if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("CLOUD_RECOVERY_READ_DENIED", file=sys.stderr)
        sys.exit(1)
