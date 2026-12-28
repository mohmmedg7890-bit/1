"""Statement of changes in equity (opening + contributions + NI - drawings)."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def build(opening_equity, contributions=ZERO, net_income=ZERO, drawings=ZERO, other=ZERO) -> dict:
    opening = money(opening_equity)
    closing = money(opening + money(contributions) + money(net_income) - money(drawings) + money(other))
    return {"opening": opening, "contributions": money(contributions),
            "net_income": money(net_income), "drawings": money(drawings),
            "other_movements": money(other), "closing": closing}
