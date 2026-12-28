"""Gapless-ish per-tenant/year invoice numbering with a lock."""
from __future__ import annotations
import threading


class NumberingService:
    def __init__(self):
        self._counters: dict[tuple[str, int], int] = {}
        self._lock = threading.Lock()

    def next_number(self, tenant_id: str, year: int, prefix: str = "INV") -> str:
        with self._lock:
            key = (str(tenant_id), int(year))
            self._counters[key] = self._counters.get(key, 0) + 1
            return f"{prefix}-{year}-{self._counters[key]:06d}"

    def current(self, tenant_id: str, year: int) -> int:
        return self._counters.get((str(tenant_id), int(year)), 0)
