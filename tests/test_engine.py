import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from abu_ali_tax.engine import calculate_tax_period
from abu_ali_tax.ingest import load_invoices_csv
from abu_ali_tax.models import Classification, Direction, DocType, Invoice

ROOT = Path(__file__).resolve().parents[1]
VALID_VAT = "310055501200003"
START, END = date(2026, 10, 1), date(2026, 10, 31)


def inv(number="INV-1", direction=Direction.SALES, net="100000", vat="15000",
        vat_number=VALID_VAT, tax_code="STD15", classification=None,
        doc_type=DocType.INVOICE, day=5, total=None, name="طرف"):
    return Invoice(invoice_number=number, direction=direction,
                   invoice_date=date(2026, 10, day), counterparty_name=name,
                   counterparty_vat_number=vat_number, net_amount=Decimal(net),
                   vat_amount=Decimal(vat), total_amount=Decimal(total) if total else None,
                   tax_code=tax_code, classification=classification, doc_type=doc_type)


class TestCalculation(unittest.TestCase):
    def test_core_equation_output_minus_deductible_input(self):
        calc = calculate_tax_period([
            inv("S1", Direction.SALES, "100000", "15000"),
            inv("P1", Direction.PURCHASES, "80000", "12000"),
        ], START, END)
        self.assertEqual(calc.output_vat, Decimal("15000.00"))
        self.assertEqual(calc.deductible_input_vat, Decimal("12000.00"))
        self.assertEqual(calc.net_vat_due, Decimal("3000.00"))

    def test_credit_note_reduces_output(self):
        calc = calculate_tax_period([
            inv("S1", Direction.SALES, "100000", "15000"),
            inv("CN1", Direction.SALES, "5000", "750", doc_type=DocType.CREDIT_NOTE),
        ], START, END)
        self.assertEqual(calc.output_vat, Decimal("14250.00"))
        self.assertEqual(calc.sales_net_taxable, Decimal("95000.00"))

    def test_zero_rated_and_exempt_sales(self):
        calc = calculate_tax_period([
            inv("S1", Direction.SALES, "40000", "0", tax_code="EXP0"),
            inv("S2", Direction.SALES, "10000", "0", tax_code="EXEMPT"),
        ], START, END)
        self.assertEqual(calc.sales_net_zero_rated, Decimal("40000.00"))
        self.assertEqual(calc.sales_net_exempt, Decimal("10000.00"))
        self.assertEqual(calc.output_vat, Decimal("0.00"))

    def test_exempt_purchase_input_not_deductible(self):
        calc = calculate_tax_period([
            inv("P1", Direction.PURCHASES, "5000", "0", tax_code="EXEMPT"),
        ], START, END)
        self.assertEqual(calc.deductible_input_vat, Decimal("0.00"))
        self.assertEqual(calc.purchases_net_non_deductible, Decimal("5000.00"))

    def test_purchase_without_valid_vat_number_not_deducted_and_flagged(self):
        calc = calculate_tax_period([
            inv("P1", Direction.PURCHASES, "20000", "3000", vat_number=None),
        ], START, END)
        self.assertEqual(calc.deductible_input_vat, Decimal("0.00"))
        self.assertEqual(calc.purchases_vat_non_deductible, Decimal("3000.00"))
        self.assertIn("MISSING_VAT_NUMBER", {f.code for f in calc.errors})

    def test_invalid_vat_number_flagged(self):
        calc = calculate_tax_period([
            inv("P1", Direction.PURCHASES, "20000", "3000", vat_number="12345"),
        ], START, END)
        self.assertIn("INVALID_VAT_NUMBER", {f.code for f in calc.errors})
        self.assertEqual(calc.deductible_input_vat, Decimal("0.00"))

    def test_duplicate_excluded_from_totals(self):
        calc = calculate_tax_period([inv("S1"), inv("S1")], START, END)
        self.assertEqual(calc.output_vat, Decimal("15000.00"))  # counted once
        self.assertEqual(calc.excluded_duplicates, 1)
        self.assertIn("DUPLICATE_INVOICE", {f.code for f in calc.errors})

    def test_amount_and_rate_mismatch_flagged(self):
        bad_total = inv("S1", total="999999")
        bad_rate = inv("S2", net="10000", vat="999")  # expected 1500
        calc = calculate_tax_period([bad_total, bad_rate], START, END)
        codes = {f.code for f in calc.findings}
        self.assertIn("AMOUNT_MISMATCH", codes)
        self.assertIn("VAT_RATE_MISMATCH", codes)

    def test_out_of_period_excluded_and_counted(self):
        outside = inv("S-old", day=5)
        outside.invoice_date = date(2026, 9, 30)
        calc = calculate_tax_period([outside, inv("S1")], START, END)
        self.assertEqual(calc.excluded_out_of_period, 1)
        self.assertEqual(len(calc.included_invoice_numbers), 1)

    def test_unknown_tax_code_flagged(self):
        calc = calculate_tax_period([inv("S1", tax_code="WEIRD99")], START, END)
        self.assertIn("UNCLASSIFIED_TAX_CODE", {f.code for f in calc.errors})

    def test_explicit_classification_overrides_tax_code(self):
        calc = calculate_tax_period([
            inv("S1", net="10000", vat="0", tax_code="STD15",
                classification=Classification.EXEMPT),
        ], START, END)
        self.assertEqual(calc.sales_net_exempt, Decimal("10000.00"))

    def test_credit_when_input_exceeds_output(self):
        calc = calculate_tax_period([
            inv("P1", Direction.PURCHASES, "100000", "15000"),
        ], START, END)
        self.assertEqual(calc.net_vat_due, Decimal("-15000.00"))
        self.assertEqual(calc.to_dict()["net_vat_due_meaning"], "credit_carryforward")

    def test_examples_end_to_end(self):
        # Hand-checked fixture: output 15000-750=14250, deductible input 12000
        # (INV-P-002 excluded: no supplier VAT number), net due = 2250 SAR.
        invoices = (load_invoices_csv(ROOT / "examples" / "sales.csv")
                    + load_invoices_csv(ROOT / "examples" / "purchases.csv"))
        calc = calculate_tax_period(invoices, START, END)
        self.assertEqual(calc.output_vat, Decimal("14250.00"))
        self.assertEqual(calc.deductible_input_vat, Decimal("12000.00"))
        self.assertEqual(calc.net_vat_due, Decimal("2250.00"))
        self.assertEqual(calc.sales_net_zero_rated, Decimal("40000.00"))
        self.assertEqual(calc.sales_net_exempt, Decimal("10000.00"))
        self.assertEqual(calc.purchases_vat_non_deductible, Decimal("3000.00"))
        self.assertIn("INV-P-002", {f.invoice_number for f in calc.errors})


if __name__ == "__main__":
    unittest.main()
