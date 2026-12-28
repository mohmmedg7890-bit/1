"""Government capability registry.

Each capability declares whether an official machine channel is VERIFIED.
Unverified capabilities default to manual handoff: the system prepares a
packet, a human submits through the official channel, and the official
receipt is recorded. Nothing here invents an API."""
from __future__ import annotations
from dataclasses import dataclass, field

from ...core.errors import NeedsVerificationError
from ...core.ids import new_id


@dataclass
class GovernmentCapability:
    domain: str                 # tourism_licensing|ejar|balady|labor|...
    channel_verified: bool = False
    official_ref: str = ""      # official guidance/portal reference
    notes: str = ""
    id: str = field(default_factory=lambda: new_id("cap"))


class CapabilityRegistry:
    def __init__(self):
        self.capabilities: dict[str, GovernmentCapability] = {}

    def register(self, capability: GovernmentCapability) -> GovernmentCapability:
        self.capabilities[capability.domain] = capability
        return capability

    def get(self, domain: str) -> GovernmentCapability:
        capability = self.capabilities.get(domain)
        if capability is None:
            # Unknown domains are unverified by construction.
            capability = GovernmentCapability(domain=domain, channel_verified=False,
                                              notes="Not registered — treated as unverified (manual handoff).")
            self.capabilities[domain] = capability
        return capability

    def require_machine_channel(self, domain: str) -> GovernmentCapability:
        capability = self.get(domain)
        if not capability.channel_verified:
            raise NeedsVerificationError(
                f"No verified machine channel for {domain}; use manual handoff with receipt recording",
                "لا قناة آلية موثقة — التقديم اليدوي مع تسجيل الإيصال")
        return capability

    def mode_for(self, domain: str) -> str:
        return "machine" if self.get(domain).channel_verified else "manual_handoff"
