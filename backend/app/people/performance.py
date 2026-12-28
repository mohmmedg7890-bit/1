"""Performance reviews with validated rating scales."""
from __future__ import annotations
from decimal import Decimal


def validate_rating(score, scale_max: Decimal = Decimal("5")) -> Decimal:
    value = Decimal(str(score))
    if value < 0 or value > Decimal(str(scale_max)):
        from ..core.errors import ValidationAppError
        raise ValidationAppError(f"Rating {value} outside 0..{scale_max}")
    return value


def weighted_score(criteria: list[dict]) -> Decimal:
    """criteria: {name, weight_pct, score}; weights must sum to 100."""
    total_weight = sum(Decimal(str(c.get("weight_pct", 0))) for c in criteria or [])
    if total_weight != Decimal("100"):
        from ..core.errors import ValidationAppError
        raise ValidationAppError(f"Criterion weights must sum to 100, got {total_weight}")
    score = Decimal("0")
    for criterion in criteria or []:
        score += validate_rating(criterion.get("score", 0)) * Decimal(str(criterion.get("weight_pct", 0))) / Decimal("100")
    return score
