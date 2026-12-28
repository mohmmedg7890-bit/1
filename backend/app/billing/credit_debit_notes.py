"""Credit/debit notes linked to the original; cumulative caps enforced."""
from __future__ import annotations
from decimal import Decimal

from ..core.errors import ValidationAppError
from ..core.money import ZERO, money
from .models import BillingInvoice
from .validation import validate_invoice


class CreditDebitNoteService:
    def __init__(self, billing_service):
        self.billing = billing_service
        self.notes: list[BillingInvoice] = []

    def _cumulative(self, original: BillingInvoice, doc_type: str) -> Decimal:
        total = ZERO
        for note in self.notes:
            if note.original_invoice_id == original.id and note.doc_type == doc_type and note.status == "issued":
                total = money(total + note.totals()["total"])
        return total

    def create_note(self, original: BillingInvoice, doc_type: str, lines: list,
                    issue_date=None) -> BillingInvoice:
        if original.status not in ("issued", "paid", "partially_paid"):
            raise ValidationAppError("Notes can only be issued against an issued invoice")
        if doc_type not in ("credit_note", "debit_note"):
            raise ValidationAppError(f"Invalid doc_type {doc_type!r}")
        note = BillingInvoice(tenant_id=original.tenant_id, customer_name=original.customer_name,
                              customer_vat=original.customer_vat, lines=list(lines),
                              doc_type=doc_type, original_invoice_id=original.id,
                              currency=original.currency)
        errors = validate_invoice(note)
        if errors:
            raise ValidationAppError("; ".join(errors))
        if doc_type == "credit_note":
            already = self._cumulative(original, "credit_note")
            if money(already + note.totals()["total"]) > money(original.totals()["total"]):
                raise ValidationAppError(
                    "Cumulative credit notes exceed the original invoice total",
                    "تجاوز مجموع الإشعارات الدائنة قيمة الفاتورة الأصلية")
        note.status = "issued"
        note.issue_date = issue_date
        self.notes.append(note)
        return note
