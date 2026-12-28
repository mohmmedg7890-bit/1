"""Competitor research from documented observations only.

The system records what a human/tool observed (with source + date); it
never fabricates competitor prices."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.time import now_utc


@dataclass
class CompetitorObservation:
    competitor: str
    channel: str
    observed_price: object
    source_ref: str = ""
    observed_at: object = field(default_factory=now_utc)


def summarise(observations: list[CompetitorObservation]) -> dict:
    priced = [o for o in observations or [] if o.source_ref]
    return {"observations": len(observations or []), "sourced": len(priced),
            "unsourced_ignored": len(observations or []) - len(priced),
            "note": "Unsourced observations are excluded from pricing decisions."}
