"""Dead-letter queue: jobs that exhaust retries land here for review."""
from __future__ import annotations

from .models import JobRecord


class DeadLetterQueue:
    def __init__(self):
        self.entries: dict[str, JobRecord] = {}

    def push(self, job: JobRecord) -> JobRecord:
        job.status = "dead_lettered"
        self.entries[job.id] = job
        return job

    def list_for_tenant(self, tenant_id: str) -> list[JobRecord]:
        return [j for j in self.entries.values() if j.tenant_id == str(tenant_id)]

    def requeue(self, job_id: str) -> JobRecord:
        job = self.entries.pop(job_id, None)
        if job is None:
            from ..core.errors import NotFoundError
            raise NotFoundError(f"Dead-letter job not found: {job_id}")
        job.status = "queued"
        job.attempts = 0
        job.last_error = ""
        return job
