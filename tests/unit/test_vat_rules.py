import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import unittest
from datetime import date
from decimal import Decimal

from app.core.errors import NeedsVerificationError
from app.taxation.rules_registry import RulesRegistry, TaxRule


class TestVatRules(unittest.TestCase):
    def test_unapproved_rule_needs_verification(self):
        registry = RulesRegistry()
        with self.assertRaises(NeedsVerificationError):
            registry.active_rule("withholding_rate", date(2026, 10, 1))

    def test_approved_rule_resolves(self):
        registry = RulesRegistry()
        rule = TaxRule(topic="withholding_rate", version="2026.1",
                       effective_from=date(2026, 1, 1), params={"rate_pct": "5"},
                       source_ref="official-ref-1")
        registry.add(rule)
        registry.approve(rule.id, "tax-director")
        active = registry.active_rule("withholding_rate", date(2026, 10, 1))
        self.assertEqual(active.params["rate_pct"], "5")


if __name__ == "__main__":
    unittest.main()
