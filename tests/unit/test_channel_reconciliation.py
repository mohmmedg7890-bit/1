import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import unittest

from app.hospitality.channel_reconciliation import reconcile_channel


class TestChannelReconciliation(unittest.TestCase):
    def test_matching_payout(self):
        report = reconcile_channel(
            [{"id": "B1", "channel": "booking", "gross": "1000", "commission_rate": "0.15"}],
            [{"booking_id": "B1", "amount": "850"}])
        self.assertTrue(report["matched"])

    def test_short_payout_flagged(self):
        report = reconcile_channel(
            [{"id": "B1", "channel": "booking", "gross": "1000", "commission_rate": "0.15"}],
            [{"booking_id": "B1", "amount": "800"}])
        self.assertFalse(report["matched"])
        self.assertEqual(report["findings"][0]["difference"], "50.00")


if __name__ == "__main__":
    unittest.main()
