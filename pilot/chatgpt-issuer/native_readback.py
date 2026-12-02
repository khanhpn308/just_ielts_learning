"""Private save readback, not an MCP tool. P05 permits remain per owner."""
from native_auth import Denied
from native_bootstrap import read_transport
from native_transport import canonical_uuid


class PrivateReadback:
    def __init__(self, auth, session, entry_key, *, receipt_count=2):
        self._auth = auth
        self._session = canonical_uuid(session)
        if not isinstance(entry_key, str) or not entry_key or len(entry_key.encode("utf-8")) > 1000 or "\0" in entry_key:
            raise Denied("R04_READBACK_SCOPE_DENIED")
        self._entry = entry_key
        if type(receipt_count) is not int or receipt_count not in (1, 2):
            raise Denied("R04_READBACK_SCOPE_DENIED")
        self._receipt_count = receipt_count
        self._events = None

    def bind_receipts(self, event_ids):
        # Trusted caller only, after exact manifest approval and registration.
        if self._events is not None or not isinstance(event_ids, (list, tuple)) or len(event_ids) != self._receipt_count:
            raise Denied("R04_READBACK_RECEIPT_BINDING_DENIED")
        events = tuple(canonical_uuid(event) for event in event_ids)
        if len(set(events)) != self._receipt_count:
            raise Denied("R04_READBACK_RECEIPT_BINDING_DENIED")
        self._events = events

    def call(self, operation, args):
        allowed = (operation == "get_my_profile" and args == {}
                   or operation == "get_session_summary" and args == {"filters": {"session_id": self._session}}
                   or operation == "get_item_state" and args == {"filters": {"entry_keys": [self._entry]}}
                   or operation == "get_event_receipt" and self._events is not None
                   and any(args == {"filters": {"event_id": event}} for event in self._events))
        if not isinstance(args, dict) or not allowed:
            raise Denied("R04_READBACK_SCOPE_DENIED")
        return read_transport(self._auth, operation, args)

    def reader(self):
        from retrieval import Reader
        return Reader(self.call)
