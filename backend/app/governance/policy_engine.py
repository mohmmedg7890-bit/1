"""Policy engine: ALLOW / DENY / REQUIRE_APPROVAL with reasons."""
from __future__ import annotations

from ..core.errors import PermissionDeniedError
from .kill_switch import KillSwitch
from .models import DecisionKind, PolicyDecision
from .risk_classifier import RiskLevel, classify


class PolicyEngine:
    def __init__(self, kill_switch: KillSwitch | None = None,
                 approval_min_risk: RiskLevel = RiskLevel.HIGH):
        self.kill_switch = kill_switch or KillSwitch()
        self.approval_min_risk = approval_min_risk
        self._rank = {r: i for i, r in enumerate(RiskLevel)}

    def decide(self, action: str, ctx=None, amount=None, external: bool = False,
               has_approval: bool = False) -> PolicyDecision:
        risk = classify(action, amount, external)
        if self.kill_switch.is_blocked(action):
            return PolicyDecision(DecisionKind.DENY, action,
                                  ["Kill switch is active for this action category"], risk.value)
        roles = getattr(ctx, "roles", ()) if ctx is not None else ()
        if risk is RiskLevel.CRITICAL and not ({"owner", "admin", "finance_manager"} & set(roles)):
            return PolicyDecision(DecisionKind.DENY, action,
                                  ["Critical actions require owner/admin/finance_manager role"],
                                  risk.value)
        if self._rank[risk] >= self._rank[self.approval_min_risk] and not has_approval:
            return PolicyDecision(DecisionKind.REQUIRE_APPROVAL, action,
                                  [f"Risk level {risk.value} requires a frozen human approval"],
                                  risk.value)
        return PolicyDecision(DecisionKind.ALLOW, action, ["Within policy"], risk.value)

    def assert_allowed(self, action: str, ctx=None, amount=None, external: bool = False,
                       has_approval: bool = False) -> PolicyDecision:
        decision = self.decide(action, ctx, amount, external, has_approval)
        if decision.kind is DecisionKind.DENY:
            raise PermissionDeniedError("; ".join(decision.reasons))
        if decision.kind is DecisionKind.REQUIRE_APPROVAL:
            raise PermissionDeniedError(
                "Human approval required before executing this action",
                "يلزم اعتماد بشري مجمّد قبل تنفيذ هذا الإجراء")
        return decision
