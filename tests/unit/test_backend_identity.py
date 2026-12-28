"""Behavioral tests for the identity domain (authentication, MFA, privacy,
service accounts, consent, tenant-isolation helpers, schemas).

These modules were at 0% coverage: the suite imported models but never
exercised login/session/privacy behavior. Passwords are hashed once per
class (PBKDF2 600k iterations) and reused to keep the suite fast.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import unittest
from datetime import datetime, timedelta, timezone

from app.core.errors import PermissionDeniedError
from app.core.tenant_context import TenantContext, reset_tenant_context, set_tenant_context
from app.identity.authentication import AuthService, hash_password, verify_password
from app.identity.authorization import Permission
from app.identity.consent import ConsentRegistry
from app.identity.mfa import (
    generate_backup_codes,
    generate_secret,
    hash_backup_code,
    provisioning_uri,
    totp_now,
    verify_totp,
)
from app.identity.models import Role, User
from app.identity.privacy import Sensitivity, classify_field, classify_record, handle_erasure
from app.identity.schemas import InviteRequest, LoginRequest, RegisterRequest
from app.identity.service_accounts import ServiceAccount, verify_service_token
from app.identity.tenant_isolation import assert_export_scope, assert_record_tenant, rls_policy_sql, scope_filter

PASSWORD = "correct-horse-battery-staple"


def _user_with_hash(email, pw_hash, **kw):
    return User(email=email, password_hash=pw_hash, **kw)


class TestPasswordHashing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stored = hash_password(PASSWORD)

    def test_hash_format_and_verify(self):
        self.assertTrue(self.stored.startswith("pbkdf2_sha256$600000$"))
        self.assertTrue(verify_password(PASSWORD, self.stored))
        self.assertFalse(verify_password("wrong-password", self.stored))

    def test_verify_rejects_malformed_stored_hashes(self):
        for bad in ("", "garbage", "a$b$c", "pbkdf2_sha256$NaN$zz$yy",
                    "pbkdf2_sha256$600000$not-hex$00"):
            self.assertFalse(verify_password(PASSWORD, bad), bad)


class TestAuthService(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw_hash = hash_password(PASSWORD)

    def _service(self, **user_kw):
        svc = AuthService()
        user = _user_with_hash("user@example.com", self.pw_hash, **user_kw)
        svc.users_by_email[user.email] = user
        return svc, user

    def test_register_normalizes_email_and_rejects_duplicate(self):
        svc = AuthService()
        user = svc.register("Person@Example.COM", PASSWORD, "Person")
        self.assertEqual(user.email, "person@example.com")
        self.assertIn(user.email, svc.users_by_email)
        with self.assertRaises(PermissionDeniedError):
            svc.register("person@example.com", PASSWORD)

    def test_login_success_carries_membership_tenant_and_roles(self):
        svc, user = self._service()
        svc.add_membership(user.id, "acme-co", Role.ACCOUNTANT)
        svc.add_membership(user.id, "acme-co", Role.AUDITOR)
        session = svc.login("user@example.com", PASSWORD)
        self.assertEqual(session.user_id, user.id)
        self.assertEqual(session.tenant_id, "acme-co")
        self.assertEqual(set(session.roles), {"accountant", "auditor"})
        self.assertIn(session.token, svc.sessions)
        self.assertFalse(session.revoked)

    def test_login_without_membership_has_empty_tenant(self):
        svc, _ = self._service()
        session = svc.login("user@example.com", PASSWORD)
        self.assertEqual(session.tenant_id, "")
        self.assertEqual(session.roles, ())

    def test_login_rejects_unknown_wrong_and_inactive(self):
        svc, user = self._service()
        with self.assertRaises(PermissionDeniedError):
            svc.login("nobody@example.com", PASSWORD)
        with self.assertRaises(PermissionDeniedError):
            svc.login("user@example.com", "not-the-password")
        user.is_active = False
        with self.assertRaises(PermissionDeniedError):
            svc.login("user@example.com", PASSWORD)

    def test_mfa_gated_login(self):
        secret = generate_secret()
        svc, user = self._service(mfa_enabled=True, mfa_secret=secret)
        with self.assertRaises(PermissionDeniedError):  # no code
            svc.login("user@example.com", PASSWORD)
        with self.assertRaises(PermissionDeniedError):  # wrong code
            svc.login("user@example.com", PASSWORD, mfa_code="000000")
        session = svc.login("user@example.com", PASSWORD, mfa_code=totp_now(secret))
        self.assertEqual(session.user_id, user.id)

    def test_authenticate_revoke_and_revoke_all(self):
        svc, user = self._service()
        s1 = svc.login("user@example.com", PASSWORD)
        s2 = svc.login("user@example.com", PASSWORD)
        self.assertIs(svc.authenticate(s1.token), s1)
        svc.revoke(s1.token)
        with self.assertRaises(PermissionDeniedError):
            svc.authenticate(s1.token)
        svc.revoke("no-such-token")  # must not raise
        self.assertEqual(svc.revoke_all_for_user(user.id), 1)  # only s2 left
        with self.assertRaises(PermissionDeniedError):
            svc.authenticate(s2.token)
        with self.assertRaises(PermissionDeniedError):
            svc.authenticate("")


class TestMfaTotp(unittest.TestCase):
    def test_secret_shape_and_provisioning_uri(self):
        secret = generate_secret()
        self.assertEqual(len(secret), 32)
        self.assertNotIn("=", secret)
        uri = provisioning_uri(secret, "user@example.com")
        self.assertTrue(uri.startswith("otpauth://totp/"))
        self.assertIn(secret, uri)

    def test_totp_window(self):
        secret = generate_secret()
        at = 1_700_000_000.0
        code = totp_now(secret, at=at)
        self.assertTrue(verify_totp(secret, code, at=at))
        self.assertTrue(verify_totp(secret, code, at=at + 30))   # previous-step window
        self.assertFalse(verify_totp(secret, code, at=at + 90))  # outside window
        self.assertFalse(verify_totp(secret, "", at=at))
        self.assertFalse(verify_totp("", code, at=at))

    def test_backup_codes(self):
        codes = generate_backup_codes(4)
        self.assertEqual(len(codes), 4)
        self.assertEqual(hash_backup_code(codes[0]),
                         hash_backup_code(" " + codes[0].lower() + " "))


class TestPrivacyClassification(unittest.TestCase):
    def test_field_levels(self):
        self.assertIs(classify_field("user_password"), Sensitivity.SECRET)
        self.assertIs(classify_field("api_token"), Sensitivity.SECRET)
        self.assertIs(classify_field("counterparty_vat_number"), Sensitivity.CONFIDENTIAL)
        self.assertIs(classify_field("iban"), Sensitivity.CONFIDENTIAL)
        self.assertIs(classify_field("guest_email"), Sensitivity.INTERNAL)
        self.assertIs(classify_field("notes"), Sensitivity.INTERNAL)  # safe default

    def test_record_takes_highest_level(self):
        self.assertIs(classify_record({}), Sensitivity.PUBLIC)
        self.assertIs(classify_record({"notes": "x"}), Sensitivity.INTERNAL)
        self.assertIs(classify_record({"email": "a@b.c", "vat_number": "3"}),
                      Sensitivity.CONFIDENTIAL)
        self.assertIs(classify_record({"vat_number": "3", "password_hash": "x"}),
                      Sensitivity.SECRET)

    def test_erasure_under_legal_hold_anonymises_only_sensitive(self):
        record = {"name": "Keep Me", "vat_number": "310055501200003",
                  "password_hash": "abc", "email": "a@b.c"}
        out = handle_erasure(record, legal_hold=True)
        self.assertEqual(out["action"], "anonymised")
        self.assertEqual(out["record"]["name"], "Keep Me")
        self.assertEqual(out["record"]["email"], "a@b.c")
        self.assertNotEqual(out["record"]["vat_number"], record["vat_number"])
        self.assertNotEqual(out["record"]["password_hash"], "abc")
        self.assertEqual(record["vat_number"], "310055501200003")  # input untouched

    def test_erasure_without_hold_removes_record(self):
        self.assertEqual(handle_erasure({"a": 1}), {"action": "erase", "record": {}})


class TestServiceAccounts(unittest.TestCase):
    def test_token_lifecycle_and_scopes(self):
        acct = ServiceAccount(name="sync", tenant_id="t1",
                              scopes=(Permission.TAX_APPROVE.value,))
        self.assertTrue(acct.allows(Permission.TAX_APPROVE))
        token = acct.issue_token()
        self.assertNotEqual(acct.token_hash, token)  # only the hash is stored
        self.assertTrue(acct.verify_token(token))
        self.assertFalse(acct.verify_token("wrong-token"))
        self.assertFalse(acct.verify_token(""))
        acct.deactivate()
        self.assertFalse(acct.verify_token(token))
        self.assertFalse(acct.allows(Permission.TAX_APPROVE))

    def test_wildcard_scope_and_disallowed_permission(self):
        star = ServiceAccount(name="root-svc", tenant_id="t1", scopes=("*",))
        self.assertTrue(star.allows(Permission.TAX_APPROVE))
        narrow = ServiceAccount(name="n", tenant_id="t1",
                                scopes=(Permission.TAX_APPROVE.value,))
        other = [p for p in Permission if p is not Permission.TAX_APPROVE][0]
        self.assertFalse(narrow.allows(other))

    def test_verify_service_token_matches_account_and_permission(self):
        a = ServiceAccount(name="a", tenant_id="t1", scopes=("*",))
        b = ServiceAccount(name="b", tenant_id="t1", scopes=())
        tok_a, tok_b = a.issue_token(), b.issue_token()
        found = verify_service_token([a, b], tok_a, Permission.TAX_APPROVE)
        self.assertIs(found, a)
        self.assertIsNone(verify_service_token([a, b], tok_b, Permission.TAX_APPROVE))
        self.assertIsNone(verify_service_token([], tok_a, Permission.TAX_APPROVE))


class TestConsentGrants(unittest.TestCase):
    def test_grant_expiry_revocation_and_scope(self):
        reg = ConsentRegistry()
        future = datetime.now(timezone.utc) + timedelta(days=1)
        past = datetime.now(timezone.utc) - timedelta(days=1)
        g = reg.grant("t1", "owner", "accountant1", "tax.prepare", expires_at=future)
        self.assertTrue(g.allows("tax.prepare"))
        self.assertFalse(g.allows("hotel.write"))
        self.assertTrue(reg.can("t1", "accountant1", "tax.prepare"))
        self.assertFalse(reg.can("t2", "accountant1", "tax.prepare"))  # tenant isolation
        self.assertFalse(reg.can("t1", "someone-else", "tax.prepare"))
        g.revoke()
        self.assertFalse(g.is_active())
        self.assertFalse(reg.can("t1", "accountant1", "tax.prepare"))
        expired = reg.grant("t1", "owner", "accountant1", "tax.prepare", expires_at=past)
        self.assertFalse(expired.is_active())
        star = reg.grant("t1", "owner", "auditor1", "*")
        self.assertTrue(star.allows("anything"))


class TestRequestSchemas(unittest.TestCase):
    def test_register_validation(self):
        bad = RegisterRequest(email="not-an-email", password="short").validate()
        self.assertEqual(len(bad), 2)
        ok = RegisterRequest(email="a@b.co", password="long-enough-password",
                             full_name="A").validate()
        self.assertEqual(ok, [])

    def test_login_validation(self):
        self.assertEqual(len(LoginRequest(email="", password="").validate()), 2)
        self.assertEqual(LoginRequest(email="a@b.co", password="x").validate(), [])

    def test_invite_validation(self):
        self.assertEqual(len(InviteRequest(email="", role="", company_id="").validate()), 3)
        self.assertEqual(InviteRequest(email="a@b.co", role="accountant",
                                       company_id="c1").validate(), [])


class TestTenantIsolationHelpers(unittest.TestCase):
    def setUp(self):
        self._token = set_tenant_context(None)
        self.addCleanup(reset_tenant_context, self._token)

    def test_scope_filter_uses_context_or_explicit_ctx(self):
        ctx = TenantContext(company_id="acme")
        self.assertEqual(scope_filter(ctx), {"tenant_id": "acme"})
        with self.assertRaises(PermissionDeniedError):
            scope_filter()

    def test_assert_record_tenant(self):
        ctx = TenantContext(company_id="acme")
        assert_record_tenant({"tenant_id": "acme"}, ctx)          # dict, matching
        assert_record_tenant({"tenant_id": None}, ctx)            # no tenant -> tolerated
        assert_record_tenant(object(), ctx)                       # no attr -> tolerated
        with self.assertRaises(PermissionDeniedError):
            assert_record_tenant({"tenant_id": "other"}, ctx)

    def test_assert_export_scope_counts_and_rejects_leaks(self):
        ctx = TenantContext(company_id="acme")
        rows = [{"tenant_id": "acme"}, {"tenant_id": "acme"}]
        self.assertEqual(assert_export_scope(rows, ctx), 2)
        self.assertEqual(assert_export_scope([], ctx), 0)
        with self.assertRaises(PermissionDeniedError):
            assert_export_scope(rows + [{"tenant_id": "other"}], ctx)

    def test_rls_policy_sql_shape(self):
        sql = rls_policy_sql()
        self.assertIn("CREATE POLICY tenant_isolation", sql)
        self.assertIn("current_setting('app.tenant_id', true)", sql)
        self.assertIn("WITH CHECK", sql)


if __name__ == "__main__":
    unittest.main()
