"""Analytics route handlers."""
from __future__ import annotations

from .anomaly_detection import zscore_outliers
from .financial_ratios import ratios


def _ratios(ctx, payload):
    result = ratios(payload.get("current_assets"), payload.get("current_liabilities"),
                    payload.get("total_liabilities"), payload.get("equity"),
                    payload.get("revenue"), payload.get("net_income"),
                    payload.get("total_assets"))
    return {"ok": True, **{k: (str(v) if hasattr(v, "quantize") else v) for k, v in result.items()}}


def _anomalies(ctx, payload):
    return {"ok": True, "outliers": zscore_outliers(payload.get("values", []))}


HANDLERS = {"ratios": _ratios, "anomalies": _anomalies}
