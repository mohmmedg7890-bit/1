"""Demand forecasting (moving average + trend) with named scenarios.
Outputs are estimates with their method stated — never presented as facts."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import money


def moving_average_forecast(history: list, horizon: int = 3, window: int = 3) -> dict:
    values = [Decimal(str(v)) for v in history or []]
    if not values or horizon < 1:
        return {"forecast": [], "method": "moving_average", "note": "No history supplied"}
    tail = values[-window:]
    avg = money(sum(tail) / Decimal(len(tail)))
    return {"forecast": [avg] * horizon, "method": f"moving_average(window={window})",
            "basis_last_values": [str(v) for v in tail]}


def scenarios(base_forecast: list, shocks_pct: dict[str, Decimal] | None = None) -> dict:
    shocks = shocks_pct or {"pessimistic": Decimal("-20"), "base": Decimal("0"), "optimistic": Decimal("20")}
    out = {}
    for name, pct in shocks.items():
        factor = Decimal("1") + Decimal(str(pct)) / Decimal("100")
        out[name] = [money(Decimal(str(v)) * factor) for v in base_forecast or []]
    return out
