"""Behavioral tests for governance: approval workflow (maker-checker +
snapshot binding + expiry), kill switches, policy engine, risk classifier,
action limits, dry-run previews, incident lifecycle, execution receipts.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import unittest
from datetime import timedelta
from types import SimpleNamespace

from app.core.errors import (
    ConflictError,
    InvalidTransitionError,
    NotFoundError,
    PermissionDeniedError,
    ValidationAppError,
)
from app.core.time import now_utc
from app.governance.action_limits import ActionLimits
from app.governance.approval_snapshot import assert_snapshot_unchanged, snapshot_hash, verify_snapshot
from app.governance.approval_workflow import ApprovalWorkflow
from app.governance.dry_run import DryRunRecorder, preview
from app.governance.execution_receipts import ReceiptStore
from app.governance.incident_response import IncidentResponse
from app.governance.kill_switch import KillSwitch
from app.governance.models import DecisionKind
from app.governance.policy_engine import PolicyEngine
from app.governance.risk_classifier import RiskLevel, classify, default_thresholds


class TestApprovalSnapshot(unittest.TestCase):
    def test_hash_is_order_insensitive_and_change_sensitive(self):
        payload = {"b": 2, "a": 1}
        h = snapshot_hash(payload)
        self.assertEqual(h, snapshot_hash({"a": 1, "b": 2}))
        self.assertTrue(verify_snapshot(payload, h))
        self.assertFalse(verify_snapshot({"a": 9}, h))
        self.assertFalse(verify_snapshot(payload, ""))

    def test_assert_snapshot_unchanged_raises_on_drift(self):
        h = snapshot_hash({"amount": 100})
        assert_snapshot_unchanged({"amount": 100}, h)  # no raise
        with self.assertRaises(ConflictError):
            assert_snapshot_unchanged({"amount": 101}, h)


class TestApprovalWorkflow(unittest.TestCase):
    def setUp(self):
        self.wf = ApprovalWorkflow(ttl_hours=72)

    def _submit(self, by="alice", tenant="t1", payload=None):
        return self.wf.submit("post_journal", by, tenant, payload or {"amount": 500})

    def test_submit_freezes_payload_copy(self):
        payload = {"amount": 500}
        req = self._submit(payload=payload)
        payload["amount"] = 999
        self.assertEqual(req.status, "pending")
        self.assertEqual(req.payload["amount"], 500)
        self.assertTrue(verify_snapshot({"amount": 500}, req.snapshot_hash))

    def test_maker_checker_separation(self):
        req = self._submit(by="alice")
        with self.assertRaises(PermissionDeniedError):
            self.wf.approve(req.id, approver="alice")
        approved = self.wf.approve(req.id, approver="bob", reason="reviewed")
        self.assertEqual(approved.status, "approved")
        self.assertEqual(approved.approver, "bob")
        self.assertIsNotNone(approved.decided_at)

    def test_illegal_transitions_and_unknown_ids(self):
        req = self._submit()
        self.wf.approve(req.id, approver="bob")
        with self.assertRaises(InvalidTransitionError):
            self.wf.approve(req.id, approver="carol")
        with self.assertRaises(InvalidTransitionError):
            self.wf.reject(req.id, approver="carol", reason="late")
        with self.assertRaises(NotFoundError):
            self.wf.approve("no-such-id", approver="bob")

    def test_reject_requires_reason(self):
        req = self._submit()
        with self.assertRaises(InvalidTransitionError):
            self.wf.reject(req.id, approver="bob", reason="  ")
        rejected = self.wf.reject(req.id, approver="bob", reason="missing docs")
        self.assertEqual(rejected.status, "rejected")

    def test_pending_for_tenant_filters(self):
        self._submit(tenant="t1")
        self._submit(tenant="t2")
        req = self._submit(tenant="t1")
        self.wf.approve(req.id, approver="bob")
        pending = self.wf.pending_for_tenant("t1")
        self.assertEqual(len(pending), 1)
        self.assertEqual(self.wf.pending_for_tenant("t3"), [])

    def test_validity_window_snapshot_drift_and_expiry(self):
        req = self._submit(payload={"amount": 500})
        self.assertFalse(self.wf.is_valid_now(req, {"amount": 500}))  # not approved yet
        self.wf.approve(req.id, approver="bob")
        self.assertTrue(self.wf.is_valid_now(req, {"amount": 500}))
        self.assertFalse(self.wf.is_valid_now(req, {"amount": 501}))  # drifted
        self.assertEqual(req.status, "invalidated")  # drift invalidates

        fresh = self._submit()
        self.wf.approve(fresh.id, approver="bob")
        fresh.created_at = now_utc() - timedelta(hours=200)  # beyond 72h TTL
        self.assertFalse(self.wf.is_valid_now(fresh))


class TestKillSwitch(unittest.TestCase):
    def test_category_inference_and_registration(self):
        ks = KillSwitch()
        self.assertEqual(ks.category_of("submit_return"), "external")
        self.assertEqual(ks.category_of("pay_invoice"), "payments")
        self.assertEqual(ks.category_of("post_journal"), "accounting")
        self.assertEqual(ks.category_of("close_period"), "accounting")
        self.assertEqual(ks.category_of("browser_open"), "browser")
        self.assertEqual(ks.category_of("publish_price"), "commercial")
        self.assertEqual(ks.category_of("something_else"), "something_else")
        ks.register_category("custom_action", "payments")
        self.assertEqual(ks.category_of("custom_action"), "payments")

    def test_trip_precedence_and_blocking(self):
        ks = KillSwitch()
        self.assertFalse(ks.is_blocked("pay_invoice"))
        ks.trip(category="payments")
        self.assertTrue(ks.is_blocked("pay_invoice"))
        ks.reset(category="payments")
        self.assertFalse(ks.is_blocked("pay_invoice"))
        ks.trip(tenant_id="t1")
        self.assertTrue(ks.is_blocked("anything", tenant_id="t1"))
        self.assertFalse(ks.is_blocked("anything", tenant_id="t2"))
        ks.reset(tenant_id="t1")
        ks.trip()  # global
        self.assertTrue(ks.is_blocked("post_journal", tenant_id="t2"))
        with self.assertRaises(PermissionDeniedError):
            ks.assert_not_blocked("post_journal")
        ks.reset()
        ks.assert_not_blocked("post_journal")  # no raise after reset

    def test_trip_with_category_and_tenant_trips_category_only(self):
        ks = KillSwitch()
        ks.trip(category="browser", tenant_id="t9")
        self.assertTrue(ks.is_blocked("browser_open", tenant_id="other"))
        self.assertFalse(ks.is_blocked("pay_invoice", tenant_id="t9"))


class TestRiskClassifier(unittest.TestCase):
    def test_levels(self):
        self.assertIs(classify("submit_return", 200000), RiskLevel.CRITICAL)
        self.assertIs(classify("submit_return", 100), RiskLevel.HIGH)
        self.assertIs(classify("whatever", external=True), RiskLevel.HIGH)
        self.assertIs(classify("post_journal", 200000), RiskLevel.HIGH)
        self.assertIs(classify("pay", 10), RiskLevel.MEDIUM)
        self.assertIs(classify("delete_everything"), RiskLevel.HIGH)
        self.assertIs(classify("export_data"), RiskLevel.HIGH)
        self.assertIs(classify("bulk_update"), RiskLevel.HIGH)
        self.assertIs(classify("view_dashboard"), RiskLevel.LOW)
        self.assertIs(classify("view_dashboard", None), RiskLevel.LOW)

    def test_thresholds_documented(self):
        self.assertEqual(default_thresholds()["high_amount_sar"], "100000")


class TestPolicyEngine(unittest.TestCase):
    def test_low_risk_allowed(self):
        engine = PolicyEngine()
        decision = engine.decide("view_dashboard")
        self.assertIs(decision.kind, DecisionKind.ALLOW)
        self.assertEqual(engine.assert_allowed("view_dashboard").kind, DecisionKind.ALLOW)

    def test_kill_switch_denies_first(self):
        ks = KillSwitch()
        ks.trip()
        engine = PolicyEngine(kill_switch=ks)
        self.assertIs(engine.decide("view_dashboard").kind, DecisionKind.DENY)
        with self.assertRaises(PermissionDeniedError):
            engine.assert_allowed("view_dashboard")

    def test_high_risk_requires_approval(self):
        engine = PolicyEngine()
        decision = engine.decide("submit_return", amount=100)
        self.assertIs(decision.kind, DecisionKind.REQUIRE_APPROVAL)
        with self.assertRaises(PermissionDeniedError):
            engine.assert_allowed("submit_return", amount=100)
        allowed = engine.decide("submit_return", amount=100, has_approval=True)
        self.assertIs(allowed.kind, DecisionKind.ALLOW)

    def test_critical_requires_privileged_role(self):
        engine = PolicyEngine()
        denied = engine.decide("submit_return", amount=500000)
        self.assertIs(denied.kind, DecisionKind.DENY)
        admin = SimpleNamespace(roles=("admin",))
        pending = engine.decide("submit_return", ctx=admin, amount=500000)
        self.assertIs(pending.kind, DecisionKind.REQUIRE_APPROVAL)
        ok = engine.decide("submit_return", ctx=admin, amount=500000, has_approval=True)
        self.assertIs(ok.kind, DecisionKind.ALLOW)
        accountant = SimpleNamespace(roles=("accountant",))
        self.assertIs(engine.decide("submit_return", ctx=accountant, amount=500000,
                                    has_approval=True).kind, DecisionKind.DENY)


class TestActionLimits(unittest.TestCase):
    def test_single_amount_ceiling(self):
        limits = ActionLimits(tenant_id="t1", max_single_amount="1000")
        limits.check("pay", amount="999.99", actor="a")  # ok
        limits.check("pay", amount=None, actor="a")      # no amount -> no ceiling
        with self.assertRaises(PermissionDeniedError):
            limits.check("pay", amount="1000.01", actor="a")

    def test_daily_count_limit_per_actor(self):
        limits = ActionLimits(tenant_id="t1", daily_count_limit=2)
        self.assertEqual(limits.record("pay", actor="a"), 1)
        limits.check("pay", actor="a")  # 1 < 2 ok
        self.assertEqual(limits.record("pay", actor="a"), 2)
        with self.assertRaises(PermissionDeniedError):
            limits.check("pay", actor="a")
        limits.check("pay", actor="b")  # other actor unaffected


class TestDryRunAndIncidents(unittest.TestCase):
    def test_dry_run_records_without_applying(self):
        result = preview("post_journal", [{"account": "1100", "debit": 5}])
        self.assertFalse(result.applied)
        self.assertEqual(result.to_dict()["applied"], False)
        self.assertEqual(result.planned_effects[0]["dry_run"], True)
        recorder = DryRunRecorder()
        recorder.execute({"x": 1})
        self.assertEqual(recorder.effects, [{"x": 1, "dry_run": True}])
        self.assertEqual(preview("noop", []).planned_effects, [])

    def test_incident_lifecycle_trips_kill_switch_on_containment(self):
        ks = KillSwitch()
        resp = IncidentResponse(kill_switch=ks)
        inc = resp.open_incident("Suspicious login burst", tenant_id="t1", severity="high")
        with self.assertRaises(InvalidTransitionError):
            resp.transition(inc.id, "resolved")  # open -> resolved is illegal
        contained = resp.transition(inc.id, "contained", note="isolated source")
        self.assertEqual(contained.status, "contained")
        self.assertTrue(ks.is_blocked("pay_invoice", tenant_id="t1"))
        self.assertTrue(any("Kill switch" in a for a in contained.actions_taken))
        resolved = resp.transition(inc.id, "resolved")
        self.assertEqual(resolved.status, "resolved")
        with self.assertRaises(InvalidTransitionError):
            resp.transition(inc.id, "open")  # resolved is terminal
        with self.assertRaises(NotFoundError):
            resp.transition("missing", "contained")


class TestExecutionReceipts(unittest.TestCase):
    def test_receipt_required_and_proof_lookup(self):
        store = ReceiptStore()
        with self.assertRaises(ValidationAppError):
            store.record("t1", "file_tax", "  ")
        receipt = store.record("t1", "file_tax", "ZATCA-REF-1", source="zatca",
                               evidence={"portal": "fatoora"})
        self.assertTrue(store.has_proof("t1", "file_tax"))
        self.assertTrue(store.has_proof("t1", "file_tax", "ZATCA-REF-1"))
        self.assertFalse(store.has_proof("t1", "file_tax", "OTHER"))
        self.assertFalse(store.has_proof("t2", "file_tax"))
        self.assertEqual(store.for_tenant("t1"), [receipt])
        self.assertEqual(store.for_tenant("t2"), [])

    def test_fingerprint_is_deterministic_and_sensitive(self):
        a = ReceiptStore().record("t1", "pay", "R1", source="bank", evidence={"x": 1})
        b = ReceiptStore().record("t1", "pay", "R1", source="bank", evidence={"x": 1})
        c = ReceiptStore().record("t1", "pay", "R2", source="bank", evidence={"x": 1})
        self.assertEqual(a.fingerprint(), b.fingerprint())
        self.assertNotEqual(a.fingerprint(), c.fingerprint())
        self.assertEqual(len(a.fingerprint()), 64)


if __name__ == "__main__":
    unittest.main()
