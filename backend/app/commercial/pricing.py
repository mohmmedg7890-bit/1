"""Pricing recommendations with margin floors (guardrails, not auto-publishing)."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import money


def recommend_price(cost: Decimal, target_margin_pct: Decimal, competitor_prices: list = (),
                    occupancy_rate: Decimal | None = None) -> dict:
    cost = money(cost)
    margin = Decimal(str(target_margin_pct))
    if cost <= 0:
        raise ValueError("cost must be positive")
    if margin < 0 or margin >= 100:
        raise ValueError("target margin must be in [0,100)")
    floor = money(cost / (Decimal("1") - margin / Decimal("100")))
    competitors = [money(p) for p in competitor_prices or []]
    median = None
    if competitors:
        ordered = sorted(competitors)
        median = ordered[len(ordered) // 2]
    suggestion = floor
    rationale = [f"Margin floor at {margin}% over cost {cost} = {floor}."]
    if median is not None:
        rationale.append(f"Competitor median observed at {median}.")
        # Suggest within guardrails: never below floor.
        suggestion = max(floor, min(median, money(floor * Decimal("1.15"))))
        rationale.append(f"Suggested {suggestion} (clamped to floor..floor*1.15).")
    if occupancy_rate is not None and Decimal(str(occupancy_rate)) > Decimal("0.85"):
        rationale.append("Occupancy is high (>85%): consider testing above the suggestion.")
    return {"floor_price": floor, "suggested_price": suggestion,
            "competitor_median": median, "requires_approval_before_publishing": True,
            "rationale": rationale}
