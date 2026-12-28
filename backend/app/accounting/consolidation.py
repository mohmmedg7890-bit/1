"""Consolidation: aggregate trial balances and eliminate intercompany pairs."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def consolidate(trial_balances: list[dict], eliminations: list[dict] | None = None) -> dict:
    combined: dict[str, Decimal] = {}
    for tb in trial_balances or []:
        for code, balance in (tb.get("accounts") or {}).items():
            combined[code] = money(combined.get(code, ZERO) + money(balance))
    for elim in eliminations or []:
        code = elim.get("account_code", "")
        combined[code] = money(combined.get(code, ZERO) - money(elim.get("amount", 0)))
    total = sum(combined.values(), ZERO)
    return {"accounts": {k: combined[k] for k in sorted(combined)},
            "net_sum": money(total),
            "note": "Net sum must be zero for a balanced consolidation; investigate otherwise."}
