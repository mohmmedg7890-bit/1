"""Billing documents: invoices with lines, notes, payments, refunds."""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum

from ..core.ids import new_id
from ..core.money import ZERO, money


class TaxTreatment(str, Enum):
    TAXABLE = "taxable"        # standard rate (configurable; Saudi VAT 15%)
    ZERO_RATED = "zero_rated"
    EXEMPT = "exempt"
    OUT_OF_SCOPE = "out_of_scope"


@dataclass
class InvoiceLine:
    description: str
    quantity: Decimal = Decimal("1")
    unit_price: Decimal = ZERO
    discount_pct: Decimal = ZERO
    tax_treatment: TaxTreatment = TaxTreatment.TAXABLE

    def __post_init__(self):
        self.quantity = money(self.quantity) if not isinstance(self.quantity, Decimal) else self.quantity
        self.unit_price = money(self.unit_price)
        self.discount_pct = Decimal(str(self.discount_pct))
        if isinstance(self.tax_treatment, str):
            self.tax_treatment = TaxTreatment(self.tax_treatment)

    @property
    def net_amount(self) -> Decimal:
        gross = money(Decimal(self.quantity) * self.unit_price)
        return money(gross * (Decimal("1") - self.discount_pct / Decimal("100")))


@dataclass
class BillingInvoice:
    tenant_id: str
    customer_name: str = ""
    customer_vat: str = ""
    lines: list = field(default_factory=list)
    doc_type: str = "invoice"        # invoice|credit_note|debit_note
    original_invoice_id: str = ""
    status: str = "draft"            # draft|issued|paid|partially_paid|void
    number: str = ""
    issue_date: object = None
    supply_date: object = None
    currency: str = "SAR"
    idempotency_key: str = ""
    id: str = field(default_factory=lambda: new_id("inv"))

    def totals(self, standard_rate: Decimal = Decimal("0.15")) -> dict:
        net = ZERO; vat = ZERO
        for line in self.lines:
            net = money(net + line.net_amount)
            rate = standard_rate if line.tax_treatment is TaxTreatment.TAXABLE else Decimal("0")
            vat = money(vat + money(line.net_amount * rate))
        return {"net": net, "vat": vat, "total": money(net + vat)}


@dataclass
class PaymentRecord:
    tenant_id: str
    invoice_id: str
    amount: Decimal
    method: str = "bank"      # bank|cash|card|gateway
    reference: str = ""
    kind: str = "payment"     # payment|refund
    linked_payment_id: str = ""
    id: str = field(default_factory=lambda: new_id("pay"))

    def __post_init__(self):
        self.amount = money(self.amount)
        if self.amount <= 0:
            raise ValueError("Payment amount must be positive")
