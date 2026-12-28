"""Procurement route handlers."""
from __future__ import annotations

from .stock_alerts import alerts


def _alerts(ctx, payload):
    return {"ok": True, "alerts": alerts(payload.get("stock_levels", {}),
                                         payload.get("reorder_points", {}))}


HANDLERS = {"stock_alerts": _alerts}
