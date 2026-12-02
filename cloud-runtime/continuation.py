"""Private worker operations for the single Cloud pilot continuation."""
import io
import json

from bridge import NativeBridge
from corpus import Corpus
from evidence import PIN
from native_auth import Denied, OWNER
from native_bootstrap import CLIENT, PILOT_INSTALLATION, PILOT_SESSION, RESOURCE, read_transport
from native_continuation import checked_request, finish_continuation, prepare_continuation
from native_readback import PrivateReadback
from planning import HOSTED_LIFECYCLE
from retrieval import Reader
from submission import DurableIngress, Submission


class AcknowledgedDisplay(io.StringIO):
    """Match the evidence-engine presentation to what the private browser displayed."""

    def __init__(self, item):
        super().__init__()
        self.item = item

    def flush(self):
        shown, _, _ = self.getvalue().partition("\nType SEEN")
        if json.loads(shown) != self.item:
            raise Denied("CLOUD_PRIVATE_DISPLAY_CHANGED")


def continuation(operation, payload, auth, transport, catalog):
    # The proposal can capture and validate durable evidence, but cannot authorize.
    allowed = ({"snapshot", "activity", "present_activity", "reject_activity", "observe", "uncertain"}
               if operation == "prepare" else {"list", "read"} if operation == "status"
               else {"list", "read", "authorize", "execute"} if operation == "finish" else set())
    if not allowed:
        raise Denied("CLOUD_DSE_OPERATION_DENIED")

    def request(scope, op, body):
        if op not in allowed:
            raise Denied("CLOUD_DSE_OPERATION_DENIED")
        return transport.durable(scope, op, body)

    def checked(scope, body):
        return checked_request(scope, body, catalog=catalog, owner=OWNER,
                               installation=PILOT_INSTALLATION, session=PILOT_SESSION)

    bearer = auth._token
    submission = Submission(PILOT_INSTALLATION, RESOURCE, CLIENT, bearer, request,
                            session_verifier=transport.verify)
    readback = PrivateReadback(auth, PILOT_SESSION, catalog.key, receipt_count=1)
    ingress = DurableIngress(PILOT_INSTALLATION, PILOT_SESSION, bearer, transport.authority,
                             catalog, Reader(lambda op, args: read_transport(auth, op, args)),
                             Corpus("/app/cloud-catalog", PIN, private_projection=True),
                             resource=RESOURCE, client=CLIENT, request=transport.consent,
                             opening_checkpoint={}, lifecycle_policy=HOSTED_LIFECYCLE,
                             submission=submission, session_verifier=transport.verify)
    native = NativeBridge(ingress, PILOT_SESSION)
    if operation == "prepare":
        item = {"expression": catalog.expression, "meaning_vi": catalog.introduction["meaning_vi"]}
        if payload != item:
            raise Denied("CLOUD_PRIVATE_DISPLAY_CHANGED")
        introduction = "a6f0035e-70f0-5d62-82aa-ed92d1e02e83"
        readback.bind_receipts([introduction])
        result = prepare_continuation(native, readback.reader(), io.StringIO("SEEN\n"),
                                      AcknowledgedDisplay(item), catalog=catalog,
                                      session=PILOT_SESSION, introduction=introduction,
                                      export_request=ingress.independent_review_request)
        if type(result) is not tuple:
            return result
        return {"status": "REVIEW_REQUIRED", "document": checked(*result)}
    document = checked(payload["scope"], payload["body"])
    readback.bind_receipts(document["body"]["manifest"]["required_event_ids"])
    return finish_continuation(native, readback.reader(), submission, document,
                               current_scope=transport._scope(), execute=operation == "finish")
