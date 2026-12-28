"""Anomaly detection: z-score outliers and period-over-period jumps."""
from __future__ import annotations
import statistics
from decimal import Decimal


def zscore_outliers(values: list, threshold: float = 2.5) -> list[dict]:
    nums = [float(v) for v in values or []]
    if len(nums) < 3:
        return []
    mean = statistics.fmean(nums)
    stdev = statistics.pstdev(nums)
    if stdev == 0:
        return []
    out = []
    for index, value in enumerate(nums):
        z = abs((value - mean) / stdev)
        if z > threshold:
            out.append({"index": index, "value": value, "z_score": round(z, 3),
                        "note": "Review before acting; anomalies need explanation, not auto-correction."})
    return out


def period_jumps(values: list, pct_threshold: Decimal = Decimal("30")) -> list[dict]:
    out = []
    nums = [Decimal(str(v)) for v in values or []]
    for i in range(1, len(nums)):
        if nums[i - 1] == 0:
            continue
        change = (nums[i] - nums[i - 1]) / abs(nums[i - 1]) * Decimal("100")
        if abs(change) > Decimal(str(pct_threshold)):
            out.append({"index": i, "change_pct": round(float(change), 2)})
    return out
