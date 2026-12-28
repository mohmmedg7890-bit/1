import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import unittest

from app.hospitality.hotel_metrics import compute_metrics


class TestHotelMetrics(unittest.TestCase):
    def test_known_values(self):
        m = compute_metrics(10, 8, "4000", "1200")
        self.assertEqual(m["occupancy_rate"], 0.8)
        self.assertEqual(str(m["adr"]), "500.00")
        self.assertEqual(str(m["revpar"]), "400.00")
        self.assertEqual(str(m["goppar"]), "120.00")

    def test_zero_denominators_are_gaps_not_zeros(self):
        m = compute_metrics(0, 0, "0")
        self.assertIsNone(m["occupancy_rate"])
        self.assertTrue(m["data_gaps"])


if __name__ == "__main__":
    unittest.main()
