"""People route handlers."""
from __future__ import annotations

from .attendance import day_summary, overtime_minutes


def _attendance(ctx, payload):
    summary = day_summary(payload.get("punches", []),
                          str(payload.get("shift_start", "09:00")),
                          int(payload.get("grace_minutes", 10)))
    return {"ok": True, **summary,
            "overtime_minutes": overtime_minutes(summary.get("worked_minutes", 0))}


HANDLERS = {"attendance": _attendance}
