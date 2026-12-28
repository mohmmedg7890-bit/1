"""Reorder alerts from recorded stock levels vs reorder points."""
from __future__ import annotations
from decimal import Decimal


def alerts(stock_levels: dict, reorder_points: dict) -> list[dict]:
    out = []
    for item, point in (reorder_points or {}).items():
        qty = Decimal(str((stock_levels or {}).get(item, 0)))
        if qty <= Decimal(str(point)):
            out.append({"item": item, "qty": str(qty), "reorder_point": str(point),
                        "severity": "critical" if qty == 0 else "warning"})
    return out
