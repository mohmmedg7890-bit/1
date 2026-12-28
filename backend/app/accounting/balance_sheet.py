"""Balance sheet from the trial balance (assets = liabilities + equity + NI)."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money
from .income_statement import build as _income


def build(entries_accounts: dict, net_income=None) -> dict:
    bals = {c: money(v) for c, v in (entries_accounts or {}).items()}
    assets = money(sum((v for c, v in bals.items() if c.startswith("1") and v > 0), ZERO))
    # contra assets (15xx accumulated depreciation) carry credit balances:
    contra = money(sum((-v for c, v in bals.items() if c.startswith("15") and v < 0), ZERO))
    liabilities = money(sum((-v for c, v in bals.items() if c.startswith("2")), ZERO))
    equity = money(sum((-v for c, v in bals.items() if c.startswith("3")), ZERO))
    if net_income is None:
        net_income = _income(bals)["net_income"]
    total_assets = money(assets - contra)
    total_le = money(liabilities + equity + money(net_income))
    return {"assets": total_assets, "liabilities": liabilities, "equity": equity,
            "net_income": money(net_income), "liabilities_and_equity": total_le,
            "balanced": total_assets == total_le,
            "difference": money(total_assets - total_le)}
