"""Classification scoring: points awarded vs maximum, evidence-bound."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def score(criteria: list) -> dict:
    total_max = money(sum((c.max_points for c in criteria or []), ZERO))
    total_got = money(sum((c.points_awarded for c in criteria or []), ZERO))
    if total_got > total_max:
        from ..core.errors import ValidationAppError
        raise ValidationAppError("Awarded points exceed maximum points")
    ratio = (total_got / total_max) if total_max else Decimal("0")
    return {"earned": total_got, "maximum": total_max,
            "ratio": round(float(ratio), 4),
            "criteria": [{"name": c.name, "earned": str(c.points_awarded),
                          "max": str(c.max_points), "evidence": list(c.evidence_refs)}
                         for c in criteria or []]}
