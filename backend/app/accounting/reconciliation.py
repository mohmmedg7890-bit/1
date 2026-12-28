"""Reconciliation: propose matches (score), humans confirm (no silent matching)."""
from __future__ import annotations
from datetime import date
from decimal import Decimal

from ..core.money import money


def _as_date(v):
    if isinstance(v, str):
        return date.fromisoformat(v)
    return v


def propose_matches(bank_lines: list[dict], ledger_items: list[dict],
                    date_window_days: int = 7) -> list[dict]:
    proposals = []
    for bank in bank_lines or []:
        b_amount = money(bank.get("amount", 0))
        b_date = _as_date(bank.get("date") or bank.get("txn_date"))
        best, best_score = None, -1
        for item in ledger_items or []:
            if money(item.get("amount", 0)) != b_amount:
                continue
            i_date = _as_date(item.get("date") or item.get("txn_date"))
            if b_date and i_date and abs((b_date - i_date).days) > date_window_days:
                continue
            score = 50
            ref = str(bank.get("reference") or "")
            if ref and ref in str(item.get("reference") or item.get("invoice_number") or ""):
                score += 40
            if b_date and i_date and b_date == i_date:
                score += 10
            if score > best_score:
                best, best_score = item, score
        if best is not None:
            proposals.append({"bank_id": bank.get("id"), "ledger_id": best.get("id"),
                              "amount": str(b_amount), "score": best_score,
                              "requires_confirmation": True})
    return proposals
