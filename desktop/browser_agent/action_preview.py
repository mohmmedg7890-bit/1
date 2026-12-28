"""Action preview: every state-changing action is shown before execution."""
from __future__ import annotations
from dataclasses import dataclass, field

try:
    from .navigation import NavigationPolicy
except ImportError:
    from navigation import NavigationPolicy
try:
    from .page_diagnostics import Diagnosis
except ImportError:
    from page_diagnostics import Diagnosis

STATE_CHANGING = {"click_submit", "fill_and_submit", "upload", "download_and_submit"}


@dataclass
class ActionPlan:
    kind: str
    target_url: str = ""
    description: str = ""
    field_mappings: list = field(default_factory=list)
    risks: list = field(default_factory=list)
    requires_confirmation: bool = True
    allowed: bool = False


def build_preview(kind: str, diagnosis: Diagnosis, policy: NavigationPolicy,
                  target_url: str = "", description: str = "") -> ActionPlan:
    plan = ActionPlan(kind=kind, target_url=target_url, description=description)
    if diagnosis.kind in ("captcha", "mfa"):
        plan.risks.append("Page requires a human-only step (CAPTCHA/MFA); automation must stop.")
        return plan
    if target_url and not policy.allows(target_url):
        plan.risks.append("Target host is not allowlisted by navigation policy.")
        return plan
    if kind in STATE_CHANGING:
        plan.requires_confirmation = True
        plan.risks.append("State-changing action: human confirmation required before execution.")
    plan.allowed = not plan.risks or (kind in STATE_CHANGING and len(plan.risks) == 1)
    return plan
