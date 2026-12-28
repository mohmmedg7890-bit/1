"""Income statement from the trial balance (revenue - expenses)."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def build(entries_accounts: dict, revenue_codes=None, expense_codes=None) -> dict:
    """entries_accounts: account_code -> balance (debit-positive) from
    general_ledger.balances(). Revenue accounts carry negative (credit)
    balances; expenses positive (debit) balances."""
    revenue_codes = revenue_codes or [c for c in entries_accounts if c.startswith("4")]
    expense_codes = expense_codes or [c for c in entries_accounts if c.startswith("5")]
    revenue = money(sum((-money(entries_accounts.get(c, 0)) for c in revenue_codes), ZERO))
    expenses = money(sum((money(entries_accounts.get(c, 0)) for c in expense_codes), ZERO))
    return {"revenue": revenue, "expenses": expenses,
            "net_income": money(revenue - expenses),
            "revenue_by_account": {c: money(-money(entries_accounts.get(c, 0))) for c in sorted(revenue_codes)},
            "expenses_by_account": {c: money(entries_accounts.get(c, 0)) for c in sorted(expense_codes)}}
