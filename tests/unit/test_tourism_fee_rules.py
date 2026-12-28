import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import unittest
from datetime import date

from app.core.errors import NeedsVerificationError, ValidationAppError
from app.tourism_accommodation.fee_rules import FeeRule, FeeRulesRegistry
from app.tourism_accommodation.tourism_fees import calculate_fee


class TestTourismFeeRules(unittest.TestCase):
    def test_no_rule_no_fee(self):
        with self.assertRaises(NeedsVerificationError):
            calculate_fee("hotel", FeeRulesRegistry(), date(2026, 10, 1), unit_nights=10)

    def test_rule_requires_source(self):
        with self.assertRaises(ValidationAppError):
            FeeRulesRegistry().add(FeeRule(facility_category="hotel", basis="flat_monthly",
                                           params={"amount": "100"}))

    def test_approved_rule_calculates(self):
        registry = FeeRulesRegistry()
        rule = registry.add(FeeRule(facility_category="hotel", basis="per_night_unit",
                                    params={"per_night_unit": "2"}, source_ref="official-1",
                                    effective_from=date(2026, 1, 1)))
        registry.approve(rule.id, "reviewer")
        result = calculate_fee("hotel", registry, date(2026, 10, 1), unit_nights=100)
        self.assertEqual(str(result["fee"]), "200.00")


if __name__ == "__main__":
    unittest.main()
