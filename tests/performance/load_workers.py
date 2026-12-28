"""Worker queue pressure: many jobs through the TaskRunner with retries.

Run: python3 tests/performance/load_workers.py  (guarded; prints timing)"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))

from app.automation.retry_policy import RetryPolicy
from app.automation.task_runner import TaskRunner


def main(jobs: int = 200) -> dict:
    runner = TaskRunner(RetryPolicy(max_attempts=3, base_seconds=0), sleep_fn=lambda s: None)
    started = time.time()
    ok = 0
    for i in range(jobs):
        job = runner.run("perf_probe", lambda j: None, tenant_id="perf",
                         payload={"i": i})
        if job.status == "succeeded":
            ok += 1
    elapsed = time.time() - started
    result = {"jobs": jobs, "succeeded": ok, "elapsed_s": round(elapsed, 3),
              "jobs_per_s": round(jobs / elapsed, 1) if elapsed else None}
    print(result)
    return result


if __name__ == "__main__":
    if os.environ.get("RUN_PERF") == "1":
        main(int(os.environ.get("PERF_JOBS", "200")))
    else:
        print("Set RUN_PERF=1 to execute the (synthetic) load probe.")
