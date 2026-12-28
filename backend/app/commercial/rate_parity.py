"""Rate parity: same room should not undercut itself across channels."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import money


def parity_report(rates_by_channel: dict[str, Decimal]) -> dict:
    prices = {channel: money(price) for channel, price in (rates_by_channel or {}).items()}
    if not prices:
        return {"parity_ok": False, "note": "No channel rates supplied", "findings": []}
    lowest_channel = min(prices, key=prices.get)
    lowest = prices[lowest_channel]
    findings = [{"channel": c, "price": str(p), "gap_vs_lowest": str(money(p - lowest))}
                for c, p in sorted(prices.items()) if p != lowest]
    return {"parity_ok": not findings, "lowest_channel": lowest_channel,
            "lowest_price": str(lowest), "findings": findings}
