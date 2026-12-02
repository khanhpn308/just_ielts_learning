"""Read or save using an issuer-owned native session without revoking it."""
from native_auth import Denied, HostedNativeSession, OWNER
from native_transport import canonical_uuid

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
