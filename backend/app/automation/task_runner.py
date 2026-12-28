"""Synchronous task runner with retry policy + dead-letter fallback."""
from __future__ import annotations
import time

from ..core.errors import AppError
from .dead_letter import DeadLetterQueue
from .models import JobRecord
from .retry_policy import RetryPolicy


class TaskRunner:
    def __init__(self, policy: RetryPolicy | None = None,
                 dead_letter: DeadLetterQueue | None = None, sleep_fn=time.sleep):
        self.policy = policy or RetryPolicy()
        self.dead_letter = dead_letter or DeadLetterQueue()
        self.sleep_fn = sleep_fn
        self.jobs: dict[str, JobRecord] = {}

    def run(self, kind: str, fn, tenant_id: str = "", payload: dict | None = None,
            error_code: str = "timeout") -> JobRecord:
        job = JobRecord(kind=kind, tenant_id=str(tenant_id), payload=dict(payload or {}))
        self.jobs[job.id] = job
        job.status = "running"
        while True:
            job.attempts += 1
            try:
                fn(job)
                job.status = "succeeded"
                return job
            except Exception as exc:  # noqa: BLE001 - recorded, then policy decides
                job.last_error = f"{type(exc).__name__}: {exc}"
                if self.policy.should_retry(job.attempts, error_code if isinstance(exc, AppError) else "timeout"):
                    self.sleep_fn(self.policy.delay_for(job.attempts))
                    continue
                self.dead_letter.push(job)
                return job
