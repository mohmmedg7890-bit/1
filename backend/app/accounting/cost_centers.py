"""Cost-centre allocation of shared expenses (exact-to-the-cent)."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import allocate, money


def allocate_by_keys(amount, weights: dict[str, int]) -> dict[str, Decimal]:
    keys = sorted(weights)
    parts = allocate(amount, [weights[k] for k in keys])
    return {k: parts[i] for i, k in enumerate(keys)}


def allocate_headcount(amount, headcounts: dict[str, int]) -> dict[str, Decimal]:
    return allocate_by_keys(amount, headcounts)
