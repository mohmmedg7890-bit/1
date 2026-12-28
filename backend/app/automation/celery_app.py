"""Celery application factory (broker via env; lazy import).

Without celery installed, `celery_app` is None and tasks run through
the synchronous TaskRunner — useful for tests and small deployments."""
from __future__ import annotations
import os

try:
    from celery import Celery  # type: ignore

    celery_app = Celery(
        "abu_ali",
        broker=os.environ.get("ABU_ALI_BROKER_URL", "redis://localhost:6379/0"),
        backend=os.environ.get("ABU_ALI_RESULT_BACKEND", "redis://localhost:6379/1"),
    )
    celery_app.conf.update(
        task_serializer="json",
        result_serializer="json",
        accept_content=["json"],
        task_track_started=True,
        task_acks_late=True,
        worker_prefetch_multiplier=1,
    )
except Exception:  # pragma: no cover - celery optional in this environment
    celery_app = None
