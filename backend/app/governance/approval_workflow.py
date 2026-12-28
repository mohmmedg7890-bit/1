"""Approval workflow with maker-checker separation and snapshot binding."""
from __future__ import annotations
from datetime import timedelta

from ..core.errors import InvalidTransitionError, PermissionDeniedError
from ..core.time import now_utc
from .approval_snapshot import snapshot_hash, verify_snapshot
from .models import ApprovalRequest


class ApprovalWorkflow:
    def __init__(self, ttl_hours: int = 72):
        self.requests: dict[str, ApprovalRequest] = {}
        self.ttl = timedelta(hours=ttl_hours)

    def submit(self, action: str, requested_by: str, tenant_id: str, payload: dict) -> ApprovalRequest:
        request = ApprovalRequest(action=action, requested_by=requested_by,
                                  tenant_id=str(tenant_id),
                                  snapshot_hash=snapshot_hash(payload),
                                  payload=dict(payload))
        self.requests[request.id] = request
        return request

    def _get(self, approval_id: str) -> ApprovalRequest:
        req = self.requests.get(approval_id)
        if req is None:
            from ..core.errors import NotFoundError
            raise NotFoundError(f"Approval not found: {approval_id}")
        return req

    def is_valid_now(self, req: ApprovalRequest, current_payload: dict | None = None) -> bool:
        if req.status != "approved":
            return False
        if req.created_at is not None and now_utc() > req.created_at + self.ttl:
            return False
        if current_payload is not None and not verify_snapshot(current_payload, req.snapshot_hash):
            req.status = "invalidated"
            return False
        return True

    def approve(self, approval_id: str, approver: str, reason: str = "") -> ApprovalRequest:
        req = self._get(approval_id)
        if str(approver) == str(req.requested_by):
            raise PermissionDeniedError("Requester cannot approve own request (maker-checker)",
                                        "لا يجوز للمُقدِّم اعتماد طلبه")
        if req.status != "pending":
            raise InvalidTransitionError(f"Cannot approve from status {req.status}")
        req.status = "approved"
        req.approver = approver
        req.reason = reason
        req.decided_at = now_utc()
        return req

    def reject(self, approval_id: str, approver: str, reason: str) -> ApprovalRequest:
        if not (reason or "").strip():
            raise InvalidTransitionError("Rejection requires a reason")
        req = self._get(approval_id)
        if req.status != "pending":
            raise InvalidTransitionError(f"Cannot reject from status {req.status}")
        req.status = "rejected"
        req.approver = approver
        req.reason = reason
        req.decided_at = now_utc()
        return req

    def pending_for_tenant(self, tenant_id: str) -> list[ApprovalRequest]:
        return [r for r in self.requests.values()
                if r.tenant_id == str(tenant_id) and r.status == "pending"]
