"""Automation job records."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.ids import new_id
from ..core.time import now_utc


@dataclass
class JobRecord:
    kind: str
    tenant_id: str = ""
    payload: dict = field(default_factory=dict)
    status: str = "queued"      # queued|running|succeeded|failed|dead_lettered
    attempts: int = 0
    last_error: str = ""
    id: str = field(default_factory=lambda: new_id("job"))
    created_at: object = field(default_factory=now_utc)
