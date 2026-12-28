"""Service charges: pool allocation by contract share (exact cents)."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import allocate, money


def allocate_service_charges(total_pool, shares: dict[str, int]) -> dict[str, Decimal]:
    """shares: lease_id -> weight (e.g. area). Uses largest-remainder so
    allocations sum exactly to the pool."""
    keys = sorted(shares)
    parts = allocate(total_pool, [shares[k] for k in keys])
    return {k: parts[i] for i, k in enumerate(keys)}
