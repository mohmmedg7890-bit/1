"""Commercial route handlers."""
from __future__ import annotations

from decimal import Decimal

from .channel_performance import channel_stats
from .forecasting import moving_average_forecast, scenarios
from .pricing import recommend_price


def _pricing(ctx, payload):
    result = recommend_price(payload.get("cost", 0), payload.get("target_margin_pct", 0),
                             payload.get("competitor_prices", []),
                             payload.get("occupancy_rate"))
    return {"ok": True, **{k: (str(v) if hasattr(v, "quantize") else v) for k, v in result.items()
                           if k != "competitor_median"},
            "floor_price": str(result["floor_price"]), "suggested_price": str(result["suggested_price"])}


def _forecast(ctx, payload):
    fc = moving_average_forecast(payload.get("history", []), int(payload.get("horizon", 3)))
    return {"ok": True, "forecast": [str(v) for v in fc["forecast"]], "method": fc["method"],
            "scenarios": {k: [str(x) for x in v] for k, v in scenarios(fc["forecast"]).items()}}


def _channels(ctx, payload):
    rows = channel_stats(payload.get("bookings", []))
    return {"ok": True, "channels": [{**r, "gross": str(r["gross"]), "commission": str(r["commission"])}
                                     for r in rows]}


HANDLERS = {"pricing": _pricing, "forecast": _forecast, "channels": _channels}
