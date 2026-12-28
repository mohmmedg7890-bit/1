import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import unittest

from app.core.errors import ConflictError
from app.governance.approval_snapshot import assert_snapshot_unchanged, snapshot_hash, verify_snapshot


class TestApprovalSnapshot(unittest.TestCase):
    def test_hash_stable_for_same_payload(self):
        payload = {"amount": "1500.00", "beneficiary": "x"}
        self.assertEqual(snapshot_hash(payload), snapshot_hash(dict(payload)))

    def test_change_invalidates(self):
        payload = {"amount": "1500.00"}
        digest = snapshot_hash(payload)
        payload["amount"] = "1501.00"
        self.assertFalse(verify_snapshot(payload, digest))
        with self.assertRaises(ConflictError):
            assert_snapshot_unchanged(payload, digest)


if __name__ == "__main__":
    unittest.main()
