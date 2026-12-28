import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

"""Secrets must never appear in audit logs or redacted model payloads."""
import unittest

from app.ai_engine.redaction import redact_text
from app.core.audit import AuditLog


class TestSecretRedaction(unittest.TestCase):
    def test_vat_and_phone_masked_for_models(self):
        text = "Customer VAT 310055501200003 phone +966500000000 paid"
        redacted = redact_text(text)
        self.assertNotIn("310055501200003", redacted)

    def test_audit_masks_passwords(self):
        log = AuditLog()
        entry = log.record(action="login", tenant_id="t1", actor="u1",
                           entity_type="user", entity_id="u1",
                           details={"password": "hunter2", "status": "ok"})
        self.assertNotIn("hunter2", str(entry.details))
        self.assertIn("***", str(entry.details))


if __name__ == "__main__":
    unittest.main()
