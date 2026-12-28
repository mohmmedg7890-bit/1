"""Financial statements assembled from the ledger (single source of truth)."""
from __future__ import annotations
from decimal import Decimal

from ..accounting import cash_flow as _cash_flow
from ..accounting import income_statement as _income_statement
from ..core.money import ZERO, money


def build_income_statement(entries_accounts: dict, revenue_codes=None, expense_codes=None) -> dict:
    """Delegates to the accounting projection — one calculation path only."""
    return _income_statement.build(entries_accounts, revenue_codes, expense_codes)


def build_cash_flow(opening_accounts: dict, closing_accounts: dict, net_income,
                    depreciation: Decimal = ZERO) -> dict:
    return _cash_flow.build(opening_accounts, closing_accounts, net_income, depreciation)


def summarize_balances(balances: dict) -> dict:
    total_debit = money(sum((money(v) for v in (balances or {}).values() if money(v) > 0), ZERO))
    total_credit = money(sum((-money(v) for v in (balances or {}).values() if money(v) < 0), ZERO))
    return {"total_debit_balances": total_debit, "total_credit_balances": total_credit,
            "balanced": total_debit == total_credit}
