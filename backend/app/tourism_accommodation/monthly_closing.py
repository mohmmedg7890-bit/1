"""Monthly tourism closing package checklist (no parallel re-entry)."""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class MonthlyClosing:
    facility_id: str
    month: str
    steps: dict = field(default_factory=dict)

    REQUIRED = ("records_collected", "ledger_reconciled", "fees_evaluated",
                "classification_evidence_complete", "reports_generated")

    def missing_steps(self) -> list[str]:
        return [s for s in self.REQUIRED if not (self.steps or {}).get(s)]

    def is_complete(self) -> bool:
        return not self.missing_steps()
