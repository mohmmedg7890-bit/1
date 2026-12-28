import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

import tempfile
import unittest

from desktop.abu_ali_browser.audit_logs.store import AuditLog


class TestAuditChain(unittest.TestCase):
    def test_chain_verifies(self):
        log = AuditLog()
        log.record("op", "diagnose", "tab-1", {"url": "https://zatca.gov.sa"})
        log.record("op", "execute_readonly", "navigate", {"plan_hash": "abc"})
        ok, bad = log.verify_chain()
        self.assertTrue(ok)
        self.assertIsNone(bad)

    def test_tampering_detected(self):
        log = AuditLog()
        log.record("op", "diagnose", "tab-1", {"url": "a"})
        log.record("op", "diagnose", "tab-2", {"url": "b"})
        log.entries[0]["details"]["url"] = "tampered"
        ok, bad = log.verify_chain()
        self.assertFalse(ok)
        self.assertEqual(bad, 1)

    def test_file_backed_roundtrip_and_redaction(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = f"{tmp}/audit.jsonl"
            log = AuditLog(path)
            log.record("op", "login_attempt", "user", {"password": "hunter2", "note": "ok"})
            again = AuditLog(path)
            ok, _ = again.verify_chain()
            self.assertTrue(ok)
            self.assertNotIn("hunter2", str(again.entries[0]["details"]))


if __name__ == "__main__":
    unittest.main()
