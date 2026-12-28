"""Retry queue for failed FATOORA submissions (bounded, then manual review)."""
from __future__ import annotations
from dataclasses import dataclass, field

from ...automation.dead_letter import DeadLetterQueue
from ...automation.models import JobRecord
from ...automation.retry_policy import RetryPolicy
from ...automation.task_runner import TaskRunner


@dataclass
class ZatcaRetryJob:
    tenant_id: str
    invoice_ref: str
    xml_b64: str
    mode: str
    attempts: int = 0


def submit_with_retries(job: ZatcaRetryJob, client, runner: TaskRunner | None = None,
                        dead_letter: DeadLetterQueue | None = None) -> dict:
    runner = runner or TaskRunner(policy=RetryPolicy(max_attempts=3, base_seconds=0),
                                  dead_letter=dead_letter, sleep_fn=lambda s: None)

    def _attempt(record: JobRecord):
        job.attempts += 1
        if job.mode == "clearance":
            client.clearance(job.xml_b64, job.invoice_ref, job.attempts, "")
        else:
            client.reporting(job.xml_b64, job.invoice_ref, job.attempts, "")

    record = runner.run(f"zatca_{job.mode}", _attempt, tenant_id=job.tenant_id,
                        payload={"invoice_ref": job.invoice_ref})
    return {"invoice_ref": job.invoice_ref, "status": record.status,
            "attempts": record.attempts, "error": record.last_error}
