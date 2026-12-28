"""Service-quality standards evaluation (checklist with evidence)."""
from __future__ import annotations

from ..hospitality.hotel_quality import score_checklist


def evaluate(items: list[dict], pass_threshold: float = 0.85) -> dict:
    return score_checklist(items, pass_threshold)
