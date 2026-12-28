"""Refunds strictly linked to an original payment (never free-floating)."""
from __future__ import annotations
from decimal import Decimal

from ..core.errors import ValidationAppError
from ..core.money import ZERO, money
from .models import PaymentRecord


class RefundsService:
    def __init__(self, payments):
        self.payments = payments  # PaymentsService

    def refundable(self, tenant_id: str, payment_id: str) -> Decimal:
        original = next((p for p in self.payments.payments
                         if p.id == payment_id and p.tenant_id == str(tenant_id)
                         and p.kind == "payment"), None)
        if original is None:
            from ..core.errors import NotFoundError
            raise NotFoundError(f"Payment not found: {payment_id}")
        already = money(sum((p.amount for p in self.payments.payments
                              if p.linked_payment_id == payment_id and p.kind == "refund"), ZERO))
        return money(original.amount - already)

    def create_refund(self, tenant_id: str, payment_id: str, amount, method: str = "bank",
                      reference: str = "") -> PaymentRecord:
        refundable = self.refundable(tenant_id, payment_id)
        amount = money(amount)
        if amount > refundable:
            raise ValidationAppError(
                f"Refund {amount} exceeds refundable balance {refundable}",
                "المبلغ المسترد يتجاوز الرصيد القابل للاسترداد")
        original = next(p for p in self.payments.payments if p.id == payment_id)
        refund = PaymentRecord(tenant_id=str(tenant_id), invoice_id=original.invoice_id,
                               amount=amount, method=method, reference=reference,
                               kind="refund", linked_payment_id=payment_id)
        self.payments.payments.append(refund)
        self.payments._sync_invoice_status(original.invoice_id) if hasattr(self.payments, "_sync_invoice_status") else None
        return refund
