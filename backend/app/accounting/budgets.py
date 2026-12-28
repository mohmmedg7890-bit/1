"""Budget vs actual variance."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def variance_report(budgets: list, actual_by_account: dict[str, Decimal]) -> list[dict]:
    rows = []
    for budget in budgets or []:
        actual = money((actual_by_account or {}).get(budget.account_code, ZERO))
        variance = money(budget.budgeted - actual)
        pct = None
        if budget.budgeted:
            pct = round(float(variance / money(budget.budgeted) * 100), 2)
        rows.append({"account_code": budget.account_code, "budgeted": money(budget.budgeted),
                     "actual": actual, "variance": variance, "variance_pct": pct,
                     "over_budget": actual > money(budget.budgeted)})
    return rows
