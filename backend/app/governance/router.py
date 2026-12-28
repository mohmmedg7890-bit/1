"""Governance route handlers: policy decisions + approval queue."""
from __future__ import annotations

from .approval_workflow import ApprovalWorkflow
from .policy_engine import PolicyEngine

_engine = PolicyEngine()
_workflow = ApprovalWorkflow()


def _decide(ctx, payload):
    decision = _engine.decide(str(payload.get("action", "")), ctx,
                              payload.get("amount"), bool(payload.get("external", False)))
    return {"ok": True, **decision.to_dict()}


def _submit(ctx, payload):
    req = _workflow.submit(str(payload.get("action", "")), str(payload.get("actor", "")),
                           str(getattr(ctx, "tenant_id", payload.get("tenant_id", ""))),
                           payload.get("payload") or {})
    return {"ok": True, "approval_id": req.id, "snapshot_hash": req.snapshot_hash}


def _approve(ctx, payload):
    req = _workflow.approve(str(payload.get("approval_id", "")), str(payload.get("actor", "")),
                            str(payload.get("reason", "")))
    return {"ok": True, "approval_id": req.id, "status": req.status}


def _pending(ctx, payload):
    items = _workflow.pending_for_tenant(str(payload.get("tenant_id", "")))
    return {"ok": True, "pending": [{"id": r.id, "action": r.action, "requested_by": r.requested_by} for r in items]}


HANDLERS = {"decide": _decide, "submit": _submit, "approve": _approve, "pending": _pending}
