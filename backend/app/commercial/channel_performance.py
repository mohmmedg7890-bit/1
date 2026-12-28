"""Channel performance: commission load and acquisition cost."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def channel_stats(bookings: list[dict]) -> list[dict]:
    """bookings: {channel, gross, commission, rooms}"""
    grouped: dict[str, dict] = {}
    for booking in bookings or []:
        bucket = grouped.setdefault(str(booking.get("channel", "")),
                                    {"gross": ZERO, "commission": ZERO, "bookings": 0})
        bucket["gross"] = money(bucket["gross"] + money(booking.get("gross", 0)))
        bucket["commission"] = money(bucket["commission"] + money(booking.get("commission", 0)))
        bucket["bookings"] += 1
    rows = []
    for channel, b in sorted(grouped.items()):
        rows.append({"channel": channel, "gross": b["gross"], "commission": b["commission"],
                     "commission_pct": (round(float(b["commission"] / b["gross"] * 100), 2)
                                        if b["gross"] else None),
                     "bookings": b["bookings"]})
    return rows
