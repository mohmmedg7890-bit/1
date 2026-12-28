"""Executor: runs only what preview + gate allowed. Refuses loudly."""
from __future__ import annotations

from .plans import EXTRACT, NAVIGATE, SCREENSHOT, ActionPlan


class ExecutionRefused(PermissionError):
    pass


def execute(plan: ActionPlan, engine=None, *, confirmed: bool = False,
            ticket_authorized: bool = False, diagnosis_kind: str = "",
            audit=None, actor: str = "operator") -> dict:
    """ticket_authorized must come from execution_mode gate (consumed ticket).
    confirmed mirrors the human pressing confirm on the preview."""
    if diagnosis_kind in ("login", "mfa", "captcha"):
        raise ExecutionRefused(f"Refusing to act on a human-only page ({diagnosis_kind})")
    if plan.state_changing:
        if not confirmed:
            raise ExecutionRefused("State-changing actions require explicit human confirmation")
        if not ticket_authorized:
            raise ExecutionRefused("State-changing actions require a consumed approval ticket")
        # This build's executor performs state-changing steps only through a
        # live engine with a driver hook; without one it reports honestly.
        if engine is None or not hasattr(engine, "perform"):
            raise ExecutionRefused(
                "No live driver hook attached; state-changing execution is not performed in this mode")
        result = engine.perform(plan)
        if audit is not None:
            audit.record(actor, "execute", plan.kind, {"plan_hash": plan.plan_hash()})
        return {"executed": True, "kind": plan.kind, "result": result}
    # Read-only kinds
    detail: dict = {"executed": True, "kind": plan.kind, "state_changing": False}
    if plan.kind in (NAVIGATE, EXTRACT) and engine is not None and plan.target_url:
        snapshot = engine.get(plan.target_url)
        detail["url"] = snapshot.url
        detail["title"] = snapshot.title
        if plan.kind == EXTRACT:
            detail["html_sha256"] = __import__("hashlib").sha256(
                (snapshot.html or "").encode("utf-8")).hexdigest()
    elif plan.kind == SCREENSHOT and engine is not None and plan.target_url:
        detail["screenshot_bytes"] = len(engine.screenshot_bytes(plan.target_url))
    if audit is not None:
        audit.record(actor, "execute_readonly", plan.kind, {"plan_hash": plan.plan_hash()})
    return detail
