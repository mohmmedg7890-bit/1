"""Invoice lifecycle: draft -> issued (locked). Finals are immutable;
corrections only via credit/debit notes (credit_debit_notes.py)."""
from __future__ import annotations

from ..core.errors import ConflictError, NotFoundError
from .models import BillingInvoice
from .numbering import NumberingService
from .validation import validate_invoice


class BillingService:
    def __init__(self, numbering: NumberingService | None = None):
        self.invoices: dict[tuple[str, str], BillingInvoice] = {}
        self.by_idempotency: dict[tuple[str, str], BillingInvoice] = {}
        self.numbering = numbering or NumberingService()

    def create_draft(self, invoice: BillingInvoice) -> BillingInvoice:
        if invoice.idempotency_key:
            existing = self.by_idempotency.get((invoice.tenant_id, invoice.idempotency_key))
            if existing is not None:
                return existing
        errors = validate_invoice(invoice)
        if errors:
            from ..core.errors import ValidationAppError
            raise ValidationAppError("; ".join(errors))
        self.invoices[(invoice.tenant_id, invoice.id)] = invoice
        if invoice.idempotency_key:
            self.by_idempotency[(invoice.tenant_id, invoice.idempotency_key)] = invoice
        return invoice

    def get(self, tenant_id: str, invoice_id: str) -> BillingInvoice:
        inv = self.invoices.get((str(tenant_id), str(invoice_id)))
        if inv is None:
            raise NotFoundError(f"Invoice not found: {invoice_id}")
        return inv

    def assert_mutable(self, invoice: BillingInvoice) -> None:
        if invoice.status != "draft":
            raise ConflictError("Issued invoices are immutable; use a credit/debit note",
                                "الفواتير الصادرة لا تُعدّل؛ استخدم إشعار تصحيح")

    def update_draft(self, tenant_id, invoice_id, **changes):
        inv = self.get(tenant_id, invoice_id)
        self.assert_mutable(inv)
        for key, value in changes.items():
            if hasattr(inv, key):
                setattr(inv, key, value)
        return inv

    def issue(self, tenant_id: str, invoice_id: str, issue_date) -> BillingInvoice:
        inv = self.get(tenant_id, invoice_id)
        if inv.status == "issued":
            return inv
        self.assert_mutable(inv)
        errors = validate_invoice(inv)
        if errors:
            from ..core.errors import ValidationAppError
            raise ValidationAppError("; ".join(errors))
        year = int(str(issue_date)[:4])
        inv.number = self.numbering.next_number(inv.tenant_id, year)
        inv.issue_date = issue_date
        inv.status = "issued"
        return inv

    def void_draft(self, tenant_id: str, invoice_id: str) -> BillingInvoice:
        inv = self.get(tenant_id, invoice_id)
        self.assert_mutable(inv)
        inv.status = "void"
        return inv
