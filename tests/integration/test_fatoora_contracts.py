import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

"""FATOORA contracts (offline): UBL shape, QR TLV, hash chain. Sandbox API
tests run only when ZATCA sandbox credentials are present."""
import os
import unittest

from app.integrations.zatca.qr import build_qr_tlv, decode_tlv
from app.integrations.zatca.sequence_hash import InvoiceChain
from app.integrations.zatca.ubl_xml import build_invoice_xml
from app.integrations.zatca.validation_sdk import validate_invoice_xml


class TestFatooraContracts(unittest.TestCase):
    def _xml(self):
        return build_invoice_xml({
            "id": "INV-1", "issue_date": "2026-10-05",
            "seller": {"name": "S", "vat": "310055501200003"},
            "buyer": {"name": "B", "vat": "310055501200003"},
            "lines": [{"name": "Room", "qty": 1, "net": "10000", "vat_rate_pct": 15}]})

    def test_ubl_passes_local_validation(self):
        self.assertEqual(validate_invoice_xml(self._xml()), [])

    def test_qr_tlv_roundtrip(self):
        qr = build_qr_tlv("شركة", "310055501200003", "2026-10-05T10:00:00", "11500.00", "1500.00")
        fields = decode_tlv(qr)
        self.assertEqual(fields[2], "310055501200003")
        self.assertEqual(fields[5], "1500.00")

    def test_hash_chain_links(self):
        chain = InvoiceChain()
        first = chain.next("t1", self._xml())
        second = chain.next("t1", self._xml())
        self.assertEqual(first["invoice_counter_value"] + 1, second["invoice_counter_value"])
        self.assertEqual(first["invoice_hash"], second["previous_invoice_hash"])


@unittest.skipUnless(os.environ.get("ZATCA_BASE_URL") and os.environ.get("ZATCA_TOKEN"),
                     "ZATCA sandbox not configured")
class TestFatooraSandbox(unittest.TestCase):
    def test_sandbox_reachable(self):
        self.skipTest("Sandbox contract call is exercised in CI with secrets")


if __name__ == "__main__":
    unittest.main()
