"""Channel reconciliation: expected commission/payout vs received."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def reconcile_channel(bookings: list[dict], payouts: list[dict]) -> dict:
    """bookings: {id, channel, gross, commission_rate}; payouts: {reference/booking_id, amount, channel}.
    Each booking expects a payout of gross - commission; differences are findings."""
    paid_by_ref = {}
    for payout in payouts or []:
        paid_by_ref[str(payout.get("booking_id") or payout.get("reference") or "")] = money(payout.get("amount", 0))
    findings = []
    for booking in bookings or []:
        gross = money(booking.get("gross", 0))
        commission = money(gross * Decimal(str(booking.get("commission_rate", 0))))
        expected = money(gross - commission)
        received = paid_by_ref.get(str(booking.get("id", "")), ZERO)
        if expected != received:
            findings.append({"booking_id": booking.get("id"), "channel": booking.get("channel", ""),
                             "expected_payout": str(expected), "received": str(received),
                             "difference": str(money(expected - received))})
    return {"matched": not findings, "findings": findings,
            "note": "Differences require reviewer action (chargeback, timing, or rate dispute)."}
