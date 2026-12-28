"""Tax point (تاريخ التوريد/الاستحقاق) selection by supply type.

The applicable legal rule must be confirmed per case (docs/TAX_RULES.md);
this helper encodes the common operational choices explicitly so the
chosen basis is recorded on the invoice instead of assumed silently."""
from __future__ import annotations
from enum import Enum


class SupplyKind(str, Enum):
    GOODS = "goods"
    SERVICES = "services"


def tax_point(supply_kind, delivery_date=None, service_completion_date=None,
              invoice_date=None, payment_date=None, basis: str = ""):
    """basis: delivery|completion|invoice|payment — explicit, never guessed."""
    kind = SupplyKind(supply_kind) if isinstance(supply_kind, str) else supply_kind
    chosen_basis = basis or ("delivery" if kind is SupplyKind.GOODS else "completion")
    candidates = {"delivery": delivery_date, "completion": service_completion_date,
                  "invoice": invoice_date, "payment": payment_date}
    chosen = candidates.get(chosen_basis)
    if chosen is None:
        from ..core.errors import ValidationAppError
        raise ValidationAppError(
            f"No date supplied for tax-point basis {chosen_basis!r}",
            f"لا يوجد تاريخ لأساس الاستحقاق {chosen_basis}")
    return chosen, chosen_basis
