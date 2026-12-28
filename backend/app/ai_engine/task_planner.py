"""Task planning: ordered steps with dependencies and missing inputs."""
from __future__ import annotations
from dataclasses import dataclass, field

from .intent import Intent


@dataclass
class PlanStep:
    order: int
    action: str
    tool: str = ""
    depends_on: tuple = ()
    missing_inputs: tuple = ()


@dataclass
class TaskPlan:
    intent: str
    steps: list = field(default_factory=list)
    blocked: bool = False
    blockers: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"intent": self.intent, "blocked": self.blocked, "blockers": self.blockers,
                "steps": [{"order": s.order, "action": s.action, "tool": s.tool,
                           "depends_on": list(s.depends_on),
                           "missing_inputs": list(s.missing_inputs)} for s in self.steps]}


_TEMPLATES = {
    "tax_calculate": [("collect period documents", "tax.collect"), ("run deterministic VAT engine", "tax.calculate"),
                      ("generate review report", "tax.report"), ("await human approval", "")],
    "hotel_reservation": [("check unit availability", "hotel.availability"), ("create reservation draft", "hotel.reserve")],
    "accounting_query": [("read general ledger", "accounting.ledger"), ("summarise with evidence", "")],
    "tourism_report": [("collect accommodation records", "tourism.collect"), ("reconcile with ledger", "tourism.reconcile")],
    "real_estate": [("load leases", "property.leases"), ("compute collections status", "property.collections")],
    "report_request": [("gather source data", ""), ("build report with evidence", "")],
    "approval_request": [("load pending approvals", "governance.list"), ("present frozen snapshot", "")],
}


def plan_tasks(intent: Intent, available_inputs: dict | None = None) -> TaskPlan:
    template = _TEMPLATES.get(intent.name, [("clarify request with user", "")])
    steps = []
    for i, (action, tool) in enumerate(template, start=1):
        steps.append(PlanStep(order=i, action=action, tool=tool,
                              depends_on=(i - 1,) if i > 1 else ()))
    plan = TaskPlan(intent=intent.name, steps=steps)
    if intent.level == "insufficient_evidence":
        plan.blocked = True
        plan.blockers.append("Goal is ambiguous; clarifying inputs are required before planning.")
    return plan
