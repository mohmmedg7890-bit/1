"""Dry-run previews: execute against a recorder, never against real systems."""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class DryRunResult:
    action: str
    planned_effects: list = field(default_factory=list)
    applied: bool = False

    def to_dict(self) -> dict:
        return {"action": self.action, "applied": False, "planned_effects": self.planned_effects}


class DryRunRecorder:
    """A stand-in executor that records intended effects instead of applying them."""

    def __init__(self):
        self.effects: list[dict] = []

    def execute(self, effect: dict) -> dict:
        recorded = {**effect, "dry_run": True}
        self.effects.append(recorded)
        return recorded


def preview(action: str, effects: list[dict], executor: DryRunRecorder | None = None) -> DryRunResult:
    recorder = executor or DryRunRecorder()
    for effect in effects or []:
        recorder.execute(dict(effect))
    return DryRunResult(action=action, planned_effects=list(recorder.effects))
