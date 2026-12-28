"""Tourism route handlers."""
from __future__ import annotations

from .occupancy_statistics import occupancy_stats
from .tourism_revenue import split_revenue
from .models import TourismRecord


def _summary(ctx, payload):
    records = [TourismRecord(facility_id=str(r.get("facility_id", "")),
                             month=str(r.get("month", "")),
                             accommodation_revenue=r.get("accommodation_revenue", 0),
                             other_revenue=r.get("other_revenue", 0),
                             guest_nights=int(r.get("guest_nights", 0)),
                             available_unit_nights=int(r.get("available_unit_nights", 0)))
               for r in payload.get("records", [])]
    split = split_revenue(records)
    return {"ok": True, "accommodation_revenue": str(split["accommodation_revenue"]),
            "other_revenue": str(split["other_revenue"]),
            **occupancy_stats(records)}


HANDLERS = {"summary": _summary}
