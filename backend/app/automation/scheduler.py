"""Scheduler definitions (periodic tasks registered on the Celery beat).

Registered schedules are declarations; the worker executes them."""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class ScheduleEntry:
    name: str
    task: str
    cron: str                 # "0 3 * * *" style description
    enabled: bool = True
    tenant_wide: bool = True


def default_schedules() -> list[ScheduleEntry]:
    return [
        ScheduleEntry("nightly_backup_check", "automation.close_jobs.backup_check", "0 3 * * *"),
        ScheduleEntry("night_audit_all", "automation.close_jobs.night_audit_all", "0 2 * * *"),
        ScheduleEntry("connector_health", "automation.sync_jobs.connector_health", "*/15 * * * *"),
        ScheduleEntry("tax_deadline_scan", "automation.close_jobs.tax_deadline_scan", "0 8 * * *"),
        ScheduleEntry("retention_sweep", "automation.close_jobs.retention_sweep", "30 3 * * *"),
    ]


def register_on_beat(celery_app, entries: list[ScheduleEntry]) -> dict:
    schedule = {}
    for entry in entries:
        if entry.enabled:
            schedule[entry.name] = {"task": entry.task, "schedule": entry.cron}
    if celery_app is not None:
        celery_app.conf.beat_schedule = schedule
    return schedule
