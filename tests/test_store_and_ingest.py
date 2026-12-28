import csv
import json
import sqlite3
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from abu_ali_tax.ingest import load_invoices_csv, load_invoices_json, row_to_invoice
from abu_ali_tax.engine import calculate_tax_period
from abu_ali_tax.models import BankTransaction, Direction, Invoice
from abu_ali_tax.report import render_markdown_report, write_csv_lines, write_json_report
from abu_ali_tax.store import TaxStore

ROOT = Path(__file__).resolve().parents[1]
START, END = date(2026, 10, 1), date(2026, 10, 31)


def sample(number="INV-S-001", total="115000"):
    return Invoice(invoice_number=number, direction=Direction.SALES,
                   invoice_date=date(2026, 10, 5), counterparty_name="عميل",
                   counterparty_vat_number="310055501200003",
                   net_amount=Decimal("100000"), vat_amount=Decimal("15000"),
                   total_amount=Decimal(total), tax_code="STD15")


class TestIngest(unittest.TestCase):
    def test_csv_examples_load(self):
        sales = load_invoices_csv(ROOT / "examples" / "sales.csv")
        self.assertEqual(len(sales), 4)
        self.assertEqual(sales[3].doc_type.value, "credit_note")
        self.assertEqual(sales[3].signed_vat, Decimal("-750.00"))

    def test_arabic_headers_and_direction_words(self):
        row = {"رقم الفاتورة": "INV-AR-1", "النوع": "مشتريات", "التاريخ": "2026-10-02",
               "المورد": "مورد عربي", "الرقم الضريبي": "310055501200003",
               "المبلغ قبل الضريبة": "1000", "الضريبة": "150", "الإجمالي": "1150",
               "التصنيف": "خاضعة للضريبة"}
        inv = row_to_invoice(row)
        self.assertEqual(inv.direction, Direction.PURCHASES)
        self.assertEqual(inv.classification.value, "taxable")
        self.assertEqual(inv.total_amount, Decimal("1150.00"))

    def test_json_round_trip_and_bad_date_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "inv.json"
            p.write_text(json.dumps({"invoices": [{
                "invoice_number": "J1", "direction": "sales", "date": "2026-10-01",
                "net_amount": "100", "vat_amount": "15", "tax_code": "STD15"}]}),
                encoding="utf-8")
            self.assertEqual(load_invoices_json(p)[0].invoice_number, "J1")
            with self.assertRaises(ValueError):
                row_to_invoice({"invoice_number": "J2", "direction": "sales",
                                "date": "not-a-date", "net_amount": "1", "vat_amount": "0"})


class TestReport(unittest.TestCase):
    def test_markdown_json_csv_outputs(self):
        invoices = load_invoices_csv(ROOT / "examples" / "sales.csv") + \
            load_invoices_csv(ROOT / "examples" / "purchases.csv")
        calc = calculate_tax_period(invoices, START, END)
        md = render_markdown_report(calc, company_name="شركة اختبار")
        self.assertIn("2,250.00", md)
        self.assertIn("INV-P-002", md)          # risk finding is surfaced
        self.assertIn("Nafath", md)             # manual filing checklist present

        with tempfile.TemporaryDirectory() as tmp:
            jp = write_json_report(Path(tmp) / "r.json", calc, invoices)
            payload = json.loads(jp.read_text(encoding="utf-8"))
            self.assertEqual(payload["net_vat_due"], "2250.00")
            cp = write_csv_lines(Path(tmp) / "lines.csv", invoices)
            with cp.open(encoding="utf-8-sig") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 7)


class TestStore(unittest.TestCase):
    def test_invoice_round_trip_and_period_filter(self):
        with TaxStore() as store:
            store.save_invoice(sample())
            other = sample("INV-S-002")
            other.invoice_date = date(2026, 9, 1)
            store.save_invoice(other)
            self.assertEqual(store.count_invoices(), 2)
            got = store.list_invoices(START, END)
            self.assertEqual([i.invoice_number for i in got], ["INV-S-001"])
            self.assertEqual(got[0].net_amount, Decimal("100000.00"))

    def test_tax_return_snapshot_findings_and_audit(self):
        invoices = load_invoices_csv(ROOT / "examples" / "sales.csv") + \
            load_invoices_csv(ROOT / "examples" / "purchases.csv")
        calc = calculate_tax_period(invoices, START, END)
        with TaxStore() as store:
            for inv in invoices:
                store.save_invoice(inv)
            rid = store.save_tax_return(calc, status="pending_review")
            saved = store.get_tax_return(rid)
            self.assertEqual(saved["net_vat_due"], "2250.00")
            self.assertEqual(len(saved["lines"]), 5)
            self.assertTrue(store.list_findings(rid))
            store.record_review(rid, "cfo", "approve", "override: see email")
            actions = {a["action"] for a in store.list_audit()}
            self.assertIn("review_approve", actions)

    def test_bank_reconciliation_candidate_and_match(self):
        with TaxStore() as store:
            inv_id = store.save_invoice(sample())
            # incoming payment of the full invoice total (+115,000) 3 days later
            tx_id = store.add_bank_transaction(BankTransaction(
                txn_date=date(2026, 10, 8), description="payment INV-S-001",
                amount=Decimal("115000"), reference="TRX-1"))
            store.add_bank_transaction(BankTransaction(
                txn_date=date(2026, 10, 9), description="unrelated",
                amount=Decimal("999"), reference="TRX-2"))
            candidates = store.find_bank_candidates(sample(), days=30)
            self.assertEqual([c["id"] for c in candidates], [tx_id])
            store.match_invoice_to_bank(inv_id, tx_id, matched_by="accountant")
            with self.assertRaises(sqlite3.IntegrityError):
                store.match_invoice_to_bank(inv_id, tx_id, matched_by="accountant2")


class TestReferenceSchema(unittest.TestCase):
    def test_schema_sql_executes(self):
        sql = (ROOT / "db" / "schema.sql").read_text(encoding="utf-8")
        conn = sqlite3.connect(":memory:")
        conn.executescript(sql)
        tables = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertTrue({"companies", "invoices", "tax_returns", "tax_return_lines",
                         "reviews", "risk_findings", "audit_log",
                         "bank_transactions", "invoice_bank_matches"} <= tables)


if __name__ == "__main__":
    unittest.main()
