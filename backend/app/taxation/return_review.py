"""Return review: approval binds to the frozen calculation snapshot.
Any recalculation changes the hash and invalidates the approval."""
from __future__ import annotations
from decimal import Decimal

from ..core.errors import InvalidTransitionError
from ..governance.approval_snapshot import snapshot_hash, verify_snapshot
from ..governance.approval_workflow import ApprovalWorkflow


class ReturnReview:
    def __init__(self, workflow: ApprovalWorkflow | None = None):
        self.workflow = workflow or ApprovalWorkflow()
        self._snapshots: dict[str, str] = {}

    @staticmethod
    def _payload(lines: dict, net_due) -> dict:
        return {"lines": {k: str(v) for k, v in sorted((lines or {}).items())},
                "net_vat_due": str(Decimal(str(net_due)))}

    def submit(self, return_version, requested_by: str):
        payload = self._payload(return_version.lines, return_version.net_vat_due)
        self._snapshots[return_version.id] = snapshot_hash(payload)
        req = self.workflow.submit("tax_return_approve", requested_by,
                                   return_version.taxpayer_id, payload)
        return req

    def approve(self, return_version, approval_id: str, approver: str):
        expected = self._snapshots.get(return_version.id, "")
        current = snapshot_hash(self._payload(return_version.lines, return_version.net_vat_due))
        if not verify_snapshot(self._payload(return_version.lines, return_version.net_vat_due), expected):
            raise InvalidTransitionError(
                "Return data changed since submission; approval snapshot invalidated — resubmit")
        req = self.workflow.approve(approval_id, approver)
        return_version.status = "approved"
        return req

    def assert_unchanged(self, return_version) -> None:
        expected = self._snapshots.get(return_version.id)
        if expected and not verify_snapshot(
                self._payload(return_version.lines, return_version.net_vat_due), expected):
            raise InvalidTransitionError("Return changed after review snapshot; resubmit required")
