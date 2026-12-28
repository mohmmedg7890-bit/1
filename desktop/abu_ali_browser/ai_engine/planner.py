"""Intent -> ActionPlan proposals. Proposals are previews, never executions."""
from __future__ import annotations

from ..automation_engine.plans import DIAGNOSE, EXTRACT, NAVIGATE, SCREENSHOT, ActionPlan
from .intent import Intent


def propose_plan(intent: Intent, current_url: str = "") -> ActionPlan | None:
    url = intent.slots.get("url") or current_url
    if intent.kind == NAVIGATE:
        return ActionPlan(kind=NAVIGATE, target_url=url, description="Open page (read-only navigation)")
    if intent.kind == DIAGNOSE:
        return ActionPlan(kind=DIAGNOSE, target_url=url, description="Diagnose page without modifying it")
    if intent.kind == EXTRACT:
        return ActionPlan(kind=EXTRACT, target_url=url,
                          text=str(intent.slots.get("target", "text")),
                          description="Extract structured data from the page")
    if intent.kind == SCREENSHOT:
        return ActionPlan(kind=SCREENSHOT, target_url=url, description="Capture screenshot evidence")
    if intent.kind == "fill_and_submit":
        return ActionPlan(kind="fill_and_submit", target_url=url,
                          description="State-changing: requires preview, grant and ticket")
    return None
