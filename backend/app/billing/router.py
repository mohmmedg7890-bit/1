"""Billing route handlers."""
from __future__ import annotations

from ..core.money import money
from .invoice_service import BillingService
from .models import BillingInvoice, InvoiceLine
from .payments import PaymentsService

_billing = BillingService()
_payments = PaymentsService(_billing)


def _create_invoice(ctx, payload):
    lines = [InvoiceLine(description=str(l.get("description", "")),
                         quantity=l.get("quantity", 1), unit_price=money(l.get("unit_price", 0)),
                         tax_treatment=l.get("tax_treatment", "taxable"))
             for l in payload.get("lines", [])]
    invoice = BillingInvoice(tenant_id=str(payload.get("tenant_id", "")),
                             customer_name=str(payload.get("customer_name", "")),
                             customer_vat=str(payload.get("customer_vat", "")),
                             lines=lines, idempotency_key=str(payload.get("idempotency_key", "")))
    created = _billing.create_draft(invoice)
    totals = created.totals()
    return {"ok": True, "invoice_id": created.id, "status": created.status,
            "totals": {k: str(v) for k, v in totals.items()}}


def _issue(ctx, payload):
    issued = _billing.issue(str(payload.get("tenant_id", "")), str(payload.get("invoice_id", "")),
                            payload.get("issue_date", "2026-01-01"))
    return {"ok": True, "invoice_id": issued.id, "number": issued.number, "status": issued.status}


def _record_payment(ctx, payload):
    from .models import PaymentRecord
    payment = _payments.record_payment(PaymentRecord(
        tenant_id=str(payload.get("tenant_id", "")), invoice_id=str(payload.get("invoice_id", "")),
        amount=money(payload.get("amount", 0)), method=str(payload.get("method", "bank")),
        reference=str(payload.get("reference", ""))))
    return {"ok": True, "payment_id": payment.id}


HANDLERS = {"create_invoice": _create_invoice, "issue": _issue, "record_payment": _record_payment}
