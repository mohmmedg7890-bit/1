"""Hotel operational reports from reservations/metrics inputs."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money
from ..hospitality.hotel_metrics import compute_metrics


def hotel_report(tenant_id: str, period_label: str, reservations: list[dict],
                 total_units: int, room_revenue, gross_operating_profit=None) -> dict:
    sold_nights = sum(int(r.get("nights", 0)) for r in reservations or []
                      if str(r.get("status", "")) in ("in_house", "checked_out"))
    metrics = compute_metrics(total_units, sold_nights, room_revenue, gross_operating_profit)
    return {"tenant_id": tenant_id, "period": period_label, "kind": "hotel",
            "reservations_in_scope": len(reservations or []),
            "room_revenue": money(room_revenue), **metrics}
