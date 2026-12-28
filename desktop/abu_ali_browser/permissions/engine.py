"""Permission engine: readonly allowed by policy; state-changing needs a grant."""
from __future__ import annotations

import time

from ..security.policy import NavigationPolicy, host_of
from .models import ALLOW, DENY, NEEDS_APPROVAL, READONLY_ACTIONS, AuthorizationResult, Grant


class PermissionEngine:
    def __init__(self, policy: NavigationPolicy | None = None):
        self.policy = policy or NavigationPolicy()
        self.grants: list[Grant] = []

    def grant(self, action: str, host_pattern: str, granted_by: str, ttl_seconds: float | None = None) -> Grant:
        grant = Grant(action=action, host_pattern=host_pattern, granted_by=granted_by,
                      expires_at=(time.time() + ttl_seconds) if ttl_seconds else None)
        self.grants.append(grant)
        return grant

    def matching_grant(self, action: str, host: str, now: float | None = None) -> Grant | None:
        now = now or time.time()
        for grant in self.grants:
            if grant.matches(action, host) and grant.is_valid(now):
                return grant
        return None

    def check(self, action: str, url: str = "") -> AuthorizationResult:
        host = host_of(url) if url else ""
        if action in READONLY_ACTIONS:
            if url and not self.policy.allows(url):
                return AuthorizationResult(DENY, [f"Host {host} is not allowlisted by navigation policy"])
            return AuthorizationResult(ALLOW, ["Read-only action within navigation policy"])
        if url and not self.policy.allows(url):
            return AuthorizationResult(DENY, [f"Host {host} is not allowlisted by navigation policy"])
        grant = self.matching_grant(action, host)
        if grant is not None:
            return AuthorizationResult(ALLOW, [f"Grant {grant.id} by {grant.granted_by} covers {action} on {host}"])
        return AuthorizationResult(
            NEEDS_APPROVAL,
            [f"State-changing action {action!r} on {host or '(no host)'} requires a grant and an approval ticket"])
