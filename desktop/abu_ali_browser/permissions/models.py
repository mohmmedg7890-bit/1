"""Permission models: grants, tickets, authorization results."""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field

ALLOW = "allow"
DENY = "deny"
NEEDS_APPROVAL = "needs_approval"

READONLY_ACTIONS = {"diagnose", "navigate_read", "extract", "screenshot", "view"}
STATE_CHANGING_ACTIONS = {"click", "fill", "submit", "fill_and_submit", "upload", "download_execute", "send"}


@dataclass
class Grant:
    action: str
    host_pattern: str          # exact host or "*.example.sa"
    granted_by: str
    expires_at: float | None = None
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])

    def is_valid(self, now: float | None = None) -> bool:
        return self.expires_at is None or (now or time.time()) < self.expires_at

    def matches(self, action: str, host: str) -> bool:
        if self.action != action:
            return False
        pattern = self.host_pattern.lower()
        host = (host or "").lower()
        if pattern.startswith("*."):
            return host.endswith(pattern[1:])
        return host == pattern


@dataclass
class Ticket:
    plan_hash: str
    approver: str
    created_at: float = field(default_factory=time.time)
    expires_at: float = 0.0
    used: bool = False
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])

    def is_usable(self, plan_hash: str, now: float | None = None) -> bool:
        return (not self.used
                and (now or time.time()) < self.expires_at
                and self.plan_hash == plan_hash)


@dataclass
class AuthorizationResult:
    decision: str
    reasons: list = field(default_factory=list)

    @property
    def allowed(self) -> bool:
        return self.decision == ALLOW
