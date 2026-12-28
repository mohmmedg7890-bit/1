"""Attendance computation from shift punches (inputs are explicit)."""
from __future__ import annotations
from datetime import datetime, time, timedelta
from decimal import Decimal


def _to_dt(v):
    if isinstance(v, datetime):
        return v
    return datetime.fromisoformat(str(v))


def day_summary(punches: list, shift_start: str = "09:00", grace_minutes: int = 10) -> dict:
    """punches: ISO datetimes; first = in, last = out."""
    if not punches:
        return {"present": False, "worked_minutes": 0, "late_minutes": 0}
    stamps = sorted(_to_dt(p) for p in punches)
    first, last = stamps[0], stamps[-1]
    hour, minute = (int(x) for x in shift_start.split(":"))
    scheduled_start = first.replace(hour=hour, minute=minute, second=0, microsecond=0)
    late = max(0, int((first - scheduled_start).total_seconds() // 60) - grace_minutes)
    worked = int((last - first).total_seconds() // 60) if len(stamps) > 1 else 0
    return {"present": True, "worked_minutes": worked, "late_minutes": late,
            "punches": len(stamps)}


def overtime_minutes(worked_minutes: int, standard_minutes: int = 480) -> int:
    return max(0, int(worked_minutes) - int(standard_minutes))
