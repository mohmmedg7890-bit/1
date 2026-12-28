"""Reputation: aggregate VERIFIED reviews only — manipulation is refused."""
from __future__ import annotations
from decimal import Decimal


def summary(reviews: list) -> dict:
    verified = [r for r in reviews or [] if getattr(r, "verified", False)]
    rejected = len(reviews or []) - len(verified)
    if not verified:
        return {"average_rating": None, "verified_count": 0, "rejected_unverified": rejected,
                "note": "No verified reviews; unverified entries are excluded, never counted."}
    avg = sum((Decimal(str(r.rating)) for r in verified), Decimal("0")) / Decimal(len(verified))
    return {"average_rating": round(float(avg), 2), "verified_count": len(verified),
            "rejected_unverified": rejected}
