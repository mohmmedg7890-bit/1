"""Track return payments/refunds against the amount due."""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal

from ..core.ids import new_id
from ..core.money import ZERO, money


@dataclass
class TaxPayment:
    return_id: str
    amount: Decimal
    reference: str = ""
    kind: str = "payment"      # payment|refund_received
    id: str = field(default_factory=lambda: new_id("taxpay"))

    def __post_init__(self):
        self.amount = money(self.amount)


def outstanding(net_due, payments: list[TaxPayment], due_date=None, as_of=None) -> dict:
    due = money(net_due)
    paid = money(sum((p.amount for p in payments or [] if p.kind == "payment"), ZERO))
    refunded = money(sum((p.amount for p in payments or [] if p.kind == "refund_received"), ZERO))
    balance = money(due - paid + refunded)
    overdue = bool(due_date and as_of and str(as_of) > str(due_date) and balance > 0)
    return {"net_due": due, "paid": paid, "refunded": refunded, "outstanding": balance,
            "is_credit": balance < 0, "overdue": overdue}
