"""HTTP-layer tests through FastAPI TestClient: health/root, the generic
POST /{module}/{action} mounting, identity register/login/membership,
governance submit->pending->approve flow, and domain-error mapping
(AppError -> its declared HTTP status; before this suite those were 500s).
Skipped cleanly when FastAPI/httpx are not installed.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import unittest
import uuid

try:
    import fastapi  # noqa: F401
    import httpx  # noqa: F401
    from app.main import create_app
    from fastapi.testclient import TestClient
    _HTTP_AVAILABLE = True
except Exception:
    _HTTP_AVAILABLE = False


def _uniq(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


@unittest.skipUnless(_HTTP_AVAILABLE, "FastAPI/httpx not installed in this environment")
class TestBackendHttp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Handlers fall back to any ambient tenant context; make sure no
        # context leaked from another in-process test steers routing.
        from app.core.tenant_context import set_tenant_context
        cls._ctx_token = set_tenant_context(None)
        cls.client = TestClient(create_app(), raise_server_exceptions=False)

    def test_health_lists_all_modules_sorted(self):
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["status"], "ok")
        self.assertEqual(len(body["modules"]), 19)
        self.assertEqual(body["modules"], sorted(body["modules"]))
        self.assertIn("identity", body["modules"])
        self.assertIn("governance", body["modules"])

    def test_root_describes_service(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["service"], "Abu Ali AI")
        self.assertEqual(body["health"], "/health")

    def test_unknown_routes_are_404(self):
        self.assertEqual(self.client.get("/no-such-path").status_code, 404)
        self.assertEqual(self.client.post("/identity/no_such_action", json={}).status_code, 404)

    def test_register_validation_errors_returned_in_band(self):
        resp = self.client.post("/identity/register",
                                json={"email": "bad", "password": "short"})
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertFalse(body["ok"])
        self.assertEqual(len(body["errors"]), 2)

    def test_register_membership_login_flow(self):
        email = f"{_uniq('user')}@example.com"
        tenant = _uniq("acme")
        reg = self.client.post("/identity/register", json={
            "email": email, "password": "Str0ng!Passw0rd", "full_name": "Test"})
        self.assertEqual(reg.status_code, 200)
        self.assertTrue(reg.json()["ok"])
        user_id = reg.json()["user_id"]

        mem = self.client.post("/identity/membership", json={
            "user_id": user_id, "company_id": tenant, "role": "accountant"})
        self.assertEqual(mem.status_code, 200)
        self.assertTrue(mem.json()["ok"])

        login = self.client.post("/identity/login", json={
            "email": email, "password": "Str0ng!Passw0rd"})
        self.assertEqual(login.status_code, 200)
        body = login.json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["tenant_id"], tenant)
        self.assertEqual(body["roles"], ["accountant"])
        self.assertTrue(body["token"])

    def test_bad_login_maps_to_403_not_500(self):
        # Regression (B-20): PermissionDeniedError carries status 403 and a
        # bilingual payload; the app must surface it instead of a bare 500.
        email = f"{_uniq('user')}@example.com"
        self.client.post("/identity/register", json={
            "email": email, "password": "Str0ng!Passw0rd"})
        resp = self.client.post("/identity/login", json={
            "email": email, "password": "wrong-password"})
        self.assertEqual(resp.status_code, 403)
        body = resp.json()
        self.assertEqual(body["code"], "permission_denied")
        self.assertIn("message_en", body)
        self.assertIn("message_ar", body)

    def test_governance_submit_pending_approve_flow(self):
        tenant = _uniq("govco")
        actor = _uniq("maker")
        submit = self.client.post("/governance/submit", json={
            "action": "post_journal", "actor": actor, "tenant_id": tenant,
            "payload": {"amount": 500}})
        self.assertEqual(submit.status_code, 200)
        approval_id = submit.json()["approval_id"]

        pending = self.client.post("/governance/pending", json={"tenant_id": tenant})
        self.assertEqual(pending.status_code, 200)
        ids = [item["id"] for item in pending.json()["pending"]]
        self.assertIn(approval_id, ids)

        # maker-checker: the requester cannot approve their own request
        selfish = self.client.post("/governance/approve", json={
            "approval_id": approval_id, "actor": actor, "reason": "ok"})
        self.assertEqual(selfish.status_code, 403)

        approved = self.client.post("/governance/approve", json={
            "approval_id": approval_id, "actor": _uniq("checker"), "reason": "looks good"})
        self.assertEqual(approved.status_code, 200)
        self.assertEqual(approved.json()["status"], "approved")

        pending_after = self.client.post("/governance/pending", json={"tenant_id": tenant})
        self.assertNotIn(approval_id,
                         [item["id"] for item in pending_after.json()["pending"]])

    def test_governance_decide_endpoint(self):
        resp = self.client.post("/governance/decide", json={"action": "view_dashboard"})
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()["ok"])


if __name__ == "__main__":
    unittest.main()
