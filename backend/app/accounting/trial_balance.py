"""Trial balance: total debits must equal total credits."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money
from .general_ledger import balances


def build_trial_balance(entries: list, as_of=None) -> dict:
    selected = [e for e in (entries or [])
                if as_of is None or e.entry_date <= as_of]
    bals = balances(selected)
    total_debit = sum((money(v["debit"]) for v in bals.values()), ZERO)
    total_credit = sum((money(v["credit"]) for v in bals.values()), ZERO)
    return {"as_of": str(as_of) if as_of else None,
            "accounts": {code: {"debit": str(v["debit"]), "credit": str(v["credit"]),
                                 "balance": str(v["balance"])}
                         for code, v in sorted(bals.items())},
            "total_debit": money(total_debit), "total_credit": money(total_credit),
            "balanced": money(total_debit) == money(total_credit)}
