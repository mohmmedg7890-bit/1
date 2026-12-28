import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

"""External/sensitive actions require approval: policy engine + kill switch."""
import unittest

from app.governance.kill_switch import KillSwitch
from app.governance.models import DecisionKind
from app.governance.policy_engine import PolicyEngine


class TestExternalActions(unittest.TestCase):
    def test_sensitive_action_requires_approval_or_denied(self):
        engine = PolicyEngine()
        decision = engine.decide("payment_release", amount="100000", external=True)
        self.assertIn(decision.kind, (DecisionKind.REQUIRE_APPROVAL, DecisionKind.DENY))

    def test_kill_switch_blocks_everything(self):
        switch = KillSwitch()
        switch.trip()
        self.assertTrue(switch.is_blocked("payment_release"))
        self.assertTrue(switch.is_blocked("anything", tenant_id="any-tenant"))


if __name__ == "__main__":
    unittest.main()
