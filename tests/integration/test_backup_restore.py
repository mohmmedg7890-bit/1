import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

"""Backup/restore: document storage round-trip (disposable PG restore is
covered by the ops runbook + CI service container)."""
import tempfile
import unittest

from app.documents.storage import DocumentStorage


class TestBackupRestore(unittest.TestCase):
    def test_storage_roundtrip(self):
        storage = DocumentStorage(tempfile.mkdtemp())
        digest = storage.put("t1", b"backup-payload")
        self.assertTrue(storage.verify("t1", digest))
        self.assertEqual(storage.get("t1", digest), b"backup-payload")


if __name__ == "__main__":
    unittest.main()
