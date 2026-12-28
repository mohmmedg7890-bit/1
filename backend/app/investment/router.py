"""Investment route handlers."""
from __future__ import annotations

from .feasibility import assess


def _assess(ctx, payload):
    result = assess(payload.get("initial", 0), payload.get("cashflows", []),
                    payload.get("discount_rate_pct", 0))
    return {"ok": True, **{k: (str(v) if hasattr(v, "quantize") else v) for k, v in result.items()}}


HANDLERS = {"assess": _assess}
