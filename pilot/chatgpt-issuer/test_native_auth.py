"""Offline contract tests. Mock network responses are not hosted evidence."""
import base64
import json
import unittest
from native_auth import Denied, HostedNativeSession, ORIGIN, OWNER, VERSION

NOW = 2000000000
SID = "00000000-0000-4000-8000-000000000001"
KEY = "sb_publishable_offline_fixture"

def token(**changes):
    claims = {"iss": ORIGIN + "/auth/v1", "sub": OWNER, "aud": "authenticated",
              "role": "authenticated", "is_anonymous": False, "session_id": SID,
              "exp": NOW + 300}
    claims.update(changes)
    part = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
    return "e30." + part + ".fixture"

class Fake:
    def __init__(self, jwt=None):
        self.jwt = jwt or token()
        self.user = OWNER
        self.revoked = False
        self.ignore_logout = False
        self.profile_status = 200
        self.calls = []

    def __call__(self, path, method, body, bearer, schema):
        self.calls.append(path)
        if path == "/auth/v1/token?grant_type=password":
            return 200, {"access_token": self.jwt}
        if path == "/auth/v1/user":
            return 200, {"id": self.user}
        if path == "/auth/v1/logout?scope=local":
            self.revoked = not self.ignore_logout
            return 204, None
        if path == "/rest/v1/rpc/retrieve_v1":
            assert schema == "ielts_p05_api"
            assert bearer == self.jwt and body["request"]["operation"] == "get_my_profile"
            if self.revoked:
                return 403, None
            return self.profile_status, {"status": "OK", "version": VERSION,
                                         "operation": "get_my_profile", "revision": 0,
                                         "timezone": "Asia/Ho_Chi_Minh", "records": [{"revision": 0}]}
        raise AssertionError("unexpected transport operation")

class Contract(unittest.TestCase):
    def session(self, fake, clock=lambda: NOW):
        return HostedNativeSession(KEY, transport=fake, clock=clock)

    def test_valid_and_revoked(self):
        fake = Fake()
        s = self.session(fake)
        self.assertEqual(s.open("fixture"), (OWNER, SID, NOW+300))
        self.assertEqual(s.profile(), 0)
        self.assertTrue(s.close(prove_revocation=True))
        with self.assertRaises(Denied):
            s.verify(fake.jwt)

    def test_foreign_and_contract(self):
        for changes in ({"sub": SID}, {"aud":"other"}, {"iss":"https://other.invalid"},
                        {"role":"service_role"}, {"is_anonymous":True}, {"client_id":"oauth"},
                        {"session_id":"bad"}, {"exp":NOW}, {"exp":True}):
            with self.subTest(changes=changes):
                fake = Fake(token(**changes))
                with self.assertRaises(Denied):
                    self.session(fake).open("fixture")
                self.assertNotIn("/rest/v1/rpc/retrieve_v1", fake.calls)

    def test_online_owner(self):
        fake = Fake()
        fake.user = SID
        with self.assertRaises(Denied):
            self.session(fake).open("fixture")

    def test_secret_key_denied(self):
        with self.assertRaises(Denied):
            HostedNativeSession("sb_secret_fixture")

    def test_substitute_token(self):
        fake = Fake()
        s = self.session(fake)
        s.open("fixture")
        with self.assertRaises(Denied):
            s.verify(token(exp=NOW+301))

    def test_expiry_after_login(self):
        fake = Fake()
        now = [NOW]
        s = self.session(fake, lambda: now[0])
        s.open("fixture")
        now[0] += 301
        with self.assertRaises(Denied):
            s.profile()

    def test_no_reopen(self):
        s = self.session(Fake())
        s.open("fixture")
        with self.assertRaises(Denied):
            s.open("fixture")
        s.close()
        with self.assertRaises(Denied):
            s.open("fixture")

    def test_http406(self):
        fake = Fake()
        fake.profile_status = 406
        s = self.session(fake)
        s.open("fixture")
        with self.assertRaises(Denied):
            s.profile()

    def test_logout_not_revocation(self):
        fake = Fake()
        fake.ignore_logout = True
        s = self.session(fake)
        s.open("fixture")
        with self.assertRaisesRegex(Denied, "REVOKED_READ_NOT_PROVEN"):
            s.close(prove_revocation=True)

if __name__ == "__main__":
    unittest.main()
