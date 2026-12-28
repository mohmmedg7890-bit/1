"""Regulatory report payloads from verified templates only.

A report built on an unverified template is labelled \u00abيحتاج تحققاً\u00bb in its
own output — the shape is never presented as an official submission file."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money
from .occupancy_statistics import occupancy_stats
from .tourism_revenue import split_revenue


def build_monitoring_report(records: list, template_version: str = "",
                            template_verified: bool = False) -> dict:
    split = split_revenue(records)
    occ = occupancy_stats(records)
    return {"template_version": template_version or "UNVERIFIED",
            "template_status": "verified" if template_verified else "needs_verification",
            "status_ar": "موثّق" if template_verified else "يحتاج تحققاً",
            "accommodation_revenue": str(split["accommodation_revenue"]),
            "other_revenue": str(split["other_revenue"]),
            "occupancy_rate": occ["occupancy_rate"],
            "records_count": len(records or [])}
