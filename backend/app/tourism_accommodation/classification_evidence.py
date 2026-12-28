"""Evidence completeness for classification criteria."""
from __future__ import annotations


def completeness(criteria: list) -> dict:
    missing = []
    for criterion in criteria or []:
        if criterion.points_awarded > 0 and not criterion.evidence_refs:
            missing.append({"criterion": criterion.name,
                            "reason": "points awarded without evidence references"})
    return {"complete": not missing, "missing": missing,
            "note": "Points without evidence do not support a classification claim."}
