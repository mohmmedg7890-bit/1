"""CRM pipeline with stage transition guards."""
from __future__ import annotations

from ..core.errors import InvalidTransitionError
from ..core.state_machine import StateMachine
from .models import Lead

_PIPELINE = StateMachine({
    "new": {"qualified", "lost"},
    "qualified": {"proposal", "lost"},
    "proposal": {"negotiation", "won", "lost"},
    "negotiation": {"won", "lost"},
    "won": set(),
    "lost": set(),
}, initial="new")


def move_lead(lead: Lead, target: str) -> Lead:
    _PIPELINE.move(lead, target, field="stage")
    return lead


def pipeline_value(leads: list[Lead]) -> dict:
    by_stage: dict[str, dict] = {}
    for lead in leads or []:
        bucket = by_stage.setdefault(lead.stage, {"count": 0, "value": lead.value})
        bucket["count"] += 1
        from ..core.money import money
        bucket["value"] = money(bucket["value"] + (lead.value if bucket["count"] > 1 else 0)) \
            if bucket["count"] > 1 else bucket["value"]
    return by_stage
