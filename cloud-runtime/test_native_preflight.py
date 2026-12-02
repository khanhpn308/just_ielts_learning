"""Offline DSE preflight tests; never authenticate to hosted Supabase."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from native_auth import Denied, OWNER
from test_native_auth import Fake, KEY, NOW, SID, token

spec = importlib.util.spec_from_file_location("native_preflight", Path(__file__).with_name("native-preflight.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class BorrowedTests(unittest.TestCase):
    def create(self, fake=None, **changes):
        fake = fake or Fake()
        native = dict(token=fake.jwt, session=SID, exp=NOW+300)
        native.update(changes)
        return module.BorrowedNativeSession(KEY, native, transport=fake, clock=lambda: NOW)

    def test_borrow_without_login_or_logout(self):
        fake = Fake()
        auth = self.create(fake)
        self.assertEqual(auth.verify(fake.jwt), (OWNER, SID, NOW+300))
        self.assertEqual(auth.profile(), 0)
        with self.assertRaises(Denied):
            auth.open("fixture")
        self.assertFalse(auth.close())
        with self.assertRaises(Denied):
            auth.verify(fake.jwt)
        self.assertNotIn("/auth/v1/token?grant_type=password", fake.calls)
        self.assertNotIn("/auth/v1/logout?scope=local", fake.calls)

    def test_mismatched_session_expiry_owner_and_extra_fields(self):
        for changes in ({"session":"11111111-1111-4111-8111-111111111111"}, {"exp":NOW+301},
                        {"exp":True}, {"other":"fixture"}, {"token":token(sub=SID)}):
            with self.subTest(changes=changes), self.assertRaises(Denied):
                self.create(**changes)
        fake = Fake()
        fake.user = SID
        with self.assertRaises(Denied):
            self.create(fake)

    def test_revoked_profile_denied_without_logout(self):
        fake = Fake()
        auth = self.create(fake)
        fake.revoked = True
        with self.assertRaises(Denied):
            auth.profile()
        auth.detach()
        self.assertNotIn("/auth/v1/logout?scope=local", fake.calls)

    def test_exact_denial_envelopes(self):
        ingress, save = Mock(), Mock()
        ingress._run.return_value = None
        save._run.return_value = {"status": "DENIED"}
        scope = {"owner_id": OWNER, "auth_session_id": SID, "jwt_expiry": NOW + 300,
                 "installation_id": module.PILOT_INSTALLATION, "client": module.CLIENT}
        context = (module.PILOT_INSTALLATION, OWNER, module.PILOT_SESSION, SID, NOW + 300)
        module.prove_scope_denials(ingress, save, scope, context)
        self.assertEqual(ingress._run.call_count, 2)
        self.assertEqual(save._run.call_count, 3)
        self.assertTrue(all(call.args[1][1] == "snapshot" for call in save._run.call_args_list))
        save._run.return_value = {"status": "DENIED", "data": []}
        with self.assertRaises(Denied):
            module.prove_scope_denials(ingress, save, scope, context)

    def test_read_only_preflight(self):
        auth = Mock()
        auth.profile.return_value = 2
        transport = Mock()
        transport._scope.return_value = {"owner_id": OWNER, "auth_session_id": SID, "jwt_expiry":NOW+300}
        transport.authority.return_value = "Asia/Ho_Chi_Minh"
        transport.consent.return_value = {"status":"OK","owner_revision":2,"auto_save":False}
        with patch.object(module, "NativeTransport", return_value=transport):
            self.assertEqual(module.preflight(auth, Mock(), Mock()),
                             {"status":"OK","revision":2,"write_authorized":False})
            transport.authority.assert_called_once_with("context_v1",
                (module.PILOT_INSTALLATION, OWNER, module.PILOT_SESSION, SID, NOW+300))
            transport.consent.assert_called_once_with(transport._scope.return_value, "snapshot",
                {"session_id":module.PILOT_SESSION})
            transport.durable.assert_not_called()
            for invalid in ({"status":"DENIED"}, {"status":"OK","owner_revision":1,"auto_save":False},
                            {"status":"OK","owner_revision":2,"auto_save":True}):
                transport.consent.return_value = invalid
                with self.assertRaises(Denied):
                    module.preflight(auth, Mock(), Mock())
            transport.consent.return_value = {"status":"OK","owner_revision":2,"auto_save":False}
            auth.profile.side_effect = [2,3]
            with self.assertRaises(Denied):
                module.preflight(auth, Mock(), Mock())
            transport.durable.assert_not_called()


if __name__ == "__main__":
    unittest.main()
