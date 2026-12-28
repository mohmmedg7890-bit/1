import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

"""Re-importing the same records must not duplicate revenue."""
import unittest

from app.documents.data_import import import_rows


class TestImportIdempotency(unittest.TestCase):
    def test_second_import_all_duplicates(self):
        rows = [{"id": "R1", "amount": "100"}, {"id": "R2", "amount": "200"}]
        seen = set()
        first = import_rows(rows, lambda r: [], seen_keys=seen)
        second = import_rows(rows, lambda r: [], seen_keys=seen)
        self.assertEqual(len(first.accepted), 2)
        self.assertEqual(second.accepted, [])
        self.assertEqual(second.duplicates, 2)


if __name__ == "__main__":
    unittest.main()
