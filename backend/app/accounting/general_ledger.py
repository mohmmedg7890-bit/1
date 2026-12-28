"""General ledger views over posted entries (single source of truth)."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def balances(entries: list) -> dict[str, dict]:
    """Per-account debit/credit totals from posted (incl. reversed) entries:
    a reversed original stays in history; its reversal nets it to zero."""
    out: dict[str, dict] = {}
    for entry in entries or []:
        if entry.status not in ("posted", "reversed"):
            continue
        for line in entry.lines:
            bucket = out.setdefault(line.account_code, {"debit": ZERO, "credit": ZERO})
            bucket["debit"] = money(bucket["debit"] + line.debit)
            bucket["credit"] = money(bucket["credit"] + line.credit)
    for bucket in out.values():
        bucket["net_debit"] = money(bucket["debit"] - bucket["credit"])
        bucket["net_credit"] = money(bucket["credit"] - bucket["debit"])
        bucket["balance"] = money(bucket["debit"] - bucket["credit"])
    return out


def account_activity(entries: list, account_code: str) -> list:
    activity = []
    for entry in entries or []:
        if entry.status not in ("posted", "reversed"):
            continue
        for line in entry.lines:
            if line.account_code == account_code:
                activity.append({"entry_id": entry.id, "date": str(entry.entry_date),
                                 "debit": str(line.debit), "credit": str(line.credit),
                                 "description": line.description})
    return activity
