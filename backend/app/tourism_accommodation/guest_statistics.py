"""Guest statistics — aggregates only, no personal identifiers."""
from __future__ import annotations
from collections import Counter


def monthly_guest_stats(records: list[dict]) -> dict:
    """records: {month, guests, guest_nights, nationality?} — aggregates
    counts; identifiers must never enter this layer."""
    by_month: dict[str, dict] = {}
    nationalities: Counter = Counter()
    for rec in records or []:
        bucket = by_month.setdefault(str(rec.get("month", "")), {"guests": 0, "guest_nights": 0})
        bucket["guests"] += int(rec.get("guests", 0))
        bucket["guest_nights"] += int(rec.get("guest_nights", 0))
        if rec.get("nationality"):
            nationalities[str(rec["nationality"])] += int(rec.get("guests", 0))
    return {"by_month": by_month, "by_nationality": dict(nationalities),
            "total_guests": sum(b["guests"] for b in by_month.values())}
