"""Campaign ROI from attributed spend/revenue (attribution must be stated)."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import money


def roi(campaign) -> dict:
    spend = money(campaign.spend)
    revenue = money(campaign.attributed_revenue)
    net = money(revenue - spend)
    return_ = money(net / spend * Decimal("100")) if spend else None
    return {"campaign": campaign.name, "spend": spend, "attributed_revenue": revenue,
            "net": net, "roi_pct": (round(float(return_), 2) if return_ is not None else None),
            "note": "Attribution basis must be documented by the marketing owner."}
