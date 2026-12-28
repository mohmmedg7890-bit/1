"""Hotel quality checklists scored from verified items only."""
from __future__ import annotations


def score_checklist(items: list[dict], pass_threshold: float = 0.85) -> dict:
    """items: {name, weight, passed, verified}. Unverified passes count 0 —
    a quality claim without an inspector/evidence does not score."""
    total_weight = sum(float(i.get("weight", 1)) for i in items or [])
    if total_weight <= 0:
        return {"score": None, "passed": False, "note": "No checklist items supplied"}
    earned = sum(float(i.get("weight", 1)) for i in items
                 if i.get("passed") and i.get("verified"))
    score = earned / total_weight
    return {"score": round(score, 4), "passed": score >= pass_threshold,
            "threshold": pass_threshold,
            "unverified_passes": [i.get("name") for i in items if i.get("passed") and not i.get("verified")]}
