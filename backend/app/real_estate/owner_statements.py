"""Owner statements: rent collected less expenses and management fee."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def build_statement(owner_name: str, period_label: str, charges: list[dict],
                    expenses: list[dict], management_fee_pct: Decimal = Decimal("0")) -> dict:
    gross_rent = money(sum((money(c.get("amount", 0)) for c in charges or []), ZERO))
    collected = money(sum((money(c.get("paid_amount", 0)) for c in charges or []), ZERO))
    expense_total = money(sum((money(e.get("amount", 0)) for e in expenses or []), ZERO))
    fee = money(collected * Decimal(str(management_fee_pct)) / Decimal("100"))
    return {"owner": owner_name, "period": period_label, "gross_rent": gross_rent,
            "collected": collected, "outstanding": money(gross_rent - collected),
            "expenses": expense_total, "management_fee": fee,
            "net_to_owner": money(collected - expense_total - fee)}
