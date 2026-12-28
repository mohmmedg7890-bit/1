"""Honest confidence: qualitative levels from measurable coverage —
no invented percentages presented as probabilities."""
from __future__ import annotations
from enum import Enum


class ConfidenceLevel(str, Enum):
    INSUFFICIENT = "insufficient_evidence"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


def assess_coverage(required_refs: list[str], provided_refs: list[str]) -> dict:
    """Coverage = required sources actually present / required. The level
    thresholds are documented policy, not a statistical probability."""
    required = [r for r in (required_refs or []) if r]
    if not required:
        return {"coverage_ratio": 0.0, "level": ConfidenceLevel.INSUFFICIENT.value,
                "note": "No required sources were specified; treat as unverified."}
    provided = set(provided_refs or [])
    ratio = sum(1 for r in required if r in provided) / len(required)
    if ratio >= 0.99:
        level = ConfidenceLevel.HIGH
    elif ratio >= 0.75:
        level = ConfidenceLevel.MEDIUM
    elif ratio > 0:
        level = ConfidenceLevel.LOW
    else:
        level = ConfidenceLevel.INSUFFICIENT
    return {"coverage_ratio": round(ratio, 4), "level": level.value,
            "missing": [r for r in required if r not in provided]}


def level_for_numbers(numbers_traceable: bool, evidence_complete: bool) -> str:
    if numbers_traceable and evidence_complete:
        return ConfidenceLevel.HIGH.value
    if numbers_traceable:
        return ConfidenceLevel.MEDIUM.value
    return ConfidenceLevel.INSUFFICIENT.value
