"""Action executor: runs ONLY previewed, confirmed, policy-allowed plans.

In diagnostics mode (default) it refuses to perform state-changing steps
even with a driver present — read-only is the product default."""
from __future__ import annotations

try:
    from .action_preview import STATE_CHANGING, ActionPlan
except ImportError:
    from action_preview import STATE_CHANGING, ActionPlan


class DiagnosticsOnlyError(PermissionError):
    pass


def execute(plan: ActionPlan, confirmed: bool = False, driver=None,
            interactive: bool = False) -> dict:
    if plan.kind in STATE_CHANGING and not interactive:
        raise DiagnosticsOnlyError(
            "Browser agent is diagnostics-only: state-changing actions require interactive mode "
            "with a human present at the machine.")
    if plan.requires_confirmation and not confirmed:
        raise PermissionError("Action plan requires explicit human confirmation.")
    if not plan.allowed:
        raise PermissionError(f"Action plan not allowed: {plan.risks}")
    if driver is None:
        return {"executed": False, "reason": "diagnostics mode: no live driver attached",
                "plan_kind": plan.kind, "confirmed": confirmed}
    # Live execution path (selenium) is intentionally narrow: only GET-like
    # navigation to the approved target is performed by this build.
    if plan.kind == "navigate" and plan.target_url:
        driver.get(plan.target_url)
        return {"executed": True, "navigated_to": plan.target_url}
    raise DiagnosticsOnlyError(f"Live execution of {plan.kind!r} is not enabled in this build.")
