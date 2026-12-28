"""Payment receipts and application to invoices (no overpayment guessing)."""
from __future__ import annotations
from decimal import Decimal

from ..core.errors import ValidationAppError
from ..core.money import ZERO, money
from .models import PaymentRecord


class PaymentsService:
    def __init__(self, billing_service):
        self.billing = billing_service
        self.payments: list[PaymentRecord] = []

    def paid_total(self, tenant_id: str, invoice_id: str) -> Decimal:
        payments = money(sum((p.amount for p in self.payments
                               if p.tenant_id == str(tenant_id) and p.invoice_id == invoice_id
                               and p.kind == "payment"), ZERO))
        refunds = money(sum((p.amount for p in self.payments
                              if p.tenant_id == str(tenant_id) and p.invoice_id == invoice_id
                              and p.kind == "refund"), ZERO))
        return money(payments - refunds)

    def record_payment(self, payment: PaymentRecord) -> PaymentRecord:
        invoice = self.billing.get(payment.tenant_id, payment.invoice_id)
        if invoice.status not in ("issued", "partially_paid"):
            raise ValidationAppError(f"Cannot pay invoice in status {invoice.status}")
        total = money(invoice.totals()["total"])
        already = self.paid_total(payment.tenant_id, invoice.id)
        if money(already + payment.amount) > total:
            raise ValidationAppError(
                "Payment exceeds the open invoice balance; record the excess explicitly as unapplied credit",
                "الدفعة تتجاوز الرصيد المستحق")
        self.payments.append(payment)
        balance = money(already + payment.amount)
        invoice.status = "paid" if balance == total else "partially_paid"
        return payment
