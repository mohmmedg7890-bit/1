"""Extra shared helper (not in the spec tree): table-driven transitions.
Modules declare their transition tables and reuse this enforcer so illegal
jumps (e.g. CHECKED_OUT -> CONFIRMED) fail identically everywhere."""
from __future__ import annotations

from .errors import InvalidTransitionError


class StateMachine:
    def __init__(self, transitions: dict[str, set[str]], initial: str):
        self.transitions = {k: set(v) for k, v in transitions.items()}
        self.initial = initial

    def allowed(self, current: str) -> set[str]:
        return set(self.transitions.get(current, set()))

    def can(self, current: str, target: str) -> bool:
        return target in self.transitions.get(current, set())

    def assert_can(self, current: str, target: str) -> None:
        if not self.can(current, target):
            raise InvalidTransitionError(
                f"Illegal transition {current} -> {target}; allowed: {sorted(self.allowed(current))}")

    def move(self, record, target: str, field: str = "status") -> str:
        current = getattr(record, field)
        self.assert_can(current, target)
        setattr(record, field, target)
        return target
