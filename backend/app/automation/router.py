"""Automation route handlers."""
from __future__ import annotations

from .close_jobs import tax_deadline_scan
from .scheduler import default_schedules


def _schedules(ctx, payload):
    return {"ok": True, "schedules": [{"name": s.name, "task": s.task, "cron": s.cron}
                                      for s in default_schedules()]}


def _deadlines(ctx, payload):
    return {"ok": True, "overdue": tax_deadline_scan(payload.get("returns", []),
                                                    payload.get("as_of"))}


HANDLERS = {"schedules": _schedules, "deadline_scan": _deadlines}
