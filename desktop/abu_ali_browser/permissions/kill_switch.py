"""Kill switch: global / category / host emergency stop."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class KillSwitch:
    global_blocked: bool = False
    blocked_categories: set = field(default_factory=set)
    blocked_hosts: set = field(default_factory=set)

    def trip(self, scope: str = "global", ref: str = "") -> None:
        if scope == "global":
            self.global_blocked = True
        elif scope == "category":
            self.blocked_categories.add(str(ref))
        elif scope == "host":
            self.blocked_hosts.add(str(ref).lower())

    def reset(self, scope: str = "global", ref: str = "") -> None:
        if scope == "global":
            self.global_blocked = False
        elif scope == "category":
            self.blocked_categories.discard(str(ref))
        elif scope == "host":
            self.blocked_hosts.discard(str(ref).lower())

    def is_blocked(self, action: str = "", host: str = "") -> bool:
        if self.global_blocked:
            return True
        if str(host).lower() in self.blocked_hosts:
            return True
        return str(action) in self.blocked_categories
