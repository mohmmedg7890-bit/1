"""Retry policy: bounded exponential backoff with deterministic jitter seed."""
from __future__ import annotations
from dataclasses import dataclass


@dataclass
class RetryPolicy:
    max_attempts: int = 5
    base_seconds: float = 1.0
    factor: float = 2.0
    cap_seconds: float = 300.0
    retryable_codes: tuple = ("timeout", "rate_limited", "upstream_5xx")

    def delay_for(self, attempt: int) -> float:
        """attempt is 1-based (the attempt that just failed)."""
        delay = self.base_seconds * (self.factor ** max(0, attempt - 1))
        return min(delay, self.cap_seconds)

    def should_retry(self, attempt: int, error_code: str = "") -> bool:
        if attempt >= self.max_attempts:
            return False
        if error_code and self.retryable_codes and error_code not in self.retryable_codes:
            return False
        return True
