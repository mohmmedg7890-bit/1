"""Occupancy statistics from unified stay records (single source)."""
from __future__ import annotations


def occupancy_stats(records: list) -> dict:
    total_available = sum(int(r.available_unit_nights) for r in records or [])
    total_nights = sum(int(r.guest_nights) for r in records or [])
    return {"available_unit_nights": total_available, "guest_nights": total_nights,
            "occupancy_rate": (round(total_nights / total_available, 4) if total_available else None)}
