"""Executive summary assembled strictly from supplied computed figures."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def executive_summary(period_label: str, figures: dict) -> dict:
    """figures: precomputed numbers from modules (never recomputed here
    beyond pass-through, so there is exactly one calculation path)."""
    required = ("revenue", "net_profit", "cash_balance", "vat_due")
    missing = [k for k in required if figures.get(k) is None]
    return {"period": period_label,
            "figures": {k: (str(money(v)) if v is not None else None) for k, v in (figures or {}).items()},
            "missing_inputs": missing,
            "status": "incomplete" if missing else "complete",
            "note": "Missing inputs are shown as gaps — the summary never estimates them silently."}
