"""Preview: risks are computed BEFORE anything executes."""
from __future__ import annotations

from dataclasses import dataclass, field

from ..page_analyzer.analyzer import HUMAN_ONLY_KINDS, Diagnosis
from ..security.policy import NavigationPolicy
from .plans import READONLY_KINDS, ActionPlan


@dataclass
class Preview:
    plan: ActionPlan
    allowed: bool
    risks: list = field(default_factory=list)
    requires_confirmation: bool = True
    diagnosis_kind: str = ""

    @property
    def plan_hash(self) -> str:
        return self.plan.plan_hash()

    def to_dict(self) -> dict:
        return {"allowed": self.allowed, "risks": list(self.risks),
                "requires_confirmation": self.requires_confirmation,
                "diagnosis_kind": self.diagnosis_kind,
                "plan": self.plan.snapshot(), "plan_hash": self.plan_hash}


def build_preview(plan: ActionPlan, diagnosis: Diagnosis | None = None,
                  policy: NavigationPolicy | None = None) -> Preview:
    policy = policy or NavigationPolicy()
    risks: list[str] = []
    kind = diagnosis.kind if diagnosis else ""
    if kind in HUMAN_ONLY_KINDS:
        risks.append(f"Page is a human-only wall ({kind}); automation must stop")
    if plan.target_url and not policy.allows(plan.target_url):
        risks.append("Target URL is not allowlisted by navigation policy")
    if plan.kind in READONLY_KINDS:
        requires_confirmation = False
    else:
        requires_confirmation = True
        risks.append("State-changing action requires human confirmation and an approval ticket")
    allowed = not any("human-only" in r or "not allowlisted" in r for r in risks)
    return Preview(plan=plan, allowed=allowed, risks=risks,
                   requires_confirmation=requires_confirmation, diagnosis_kind=kind)
