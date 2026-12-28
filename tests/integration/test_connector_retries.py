import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

"""Connector retry: flaky transport eventually succeeds; hopeless goes to DLQ."""
import unittest

from app.automation.dead_letter import DeadLetterQueue
from app.automation.retry_policy import RetryPolicy
from app.automation.task_runner import TaskRunner


class TestConnectorRetries(unittest.TestCase):
    def test_transient_failure_recovers(self):
        calls = {"n": 0}

        def flaky(job):
            calls["n"] += 1
            if calls["n"] < 3:
                raise TimeoutError("upstream timeout")

        runner = TaskRunner(RetryPolicy(max_attempts=5, base_seconds=0), sleep_fn=lambda s: None)
        job = runner.run("connector_sync", flaky, tenant_id="t1")
        self.assertEqual(job.status, "succeeded")
        self.assertEqual(job.attempts, 3)

    def test_persistent_failure_dead_letters(self):
        runner = TaskRunner(RetryPolicy(max_attempts=3, base_seconds=0),
                            dead_letter=DeadLetterQueue(), sleep_fn=lambda s: None)

        def broken(job):
            raise RuntimeError("fatal")

        job = runner.run("connector_sync", broken, tenant_id="t1")
        self.assertEqual(job.status, "dead_lettered")
        self.assertIn(job.id, runner.dead_letter.entries)


if __name__ == "__main__":
    unittest.main()
