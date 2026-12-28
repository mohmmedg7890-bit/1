"""Governance records: decisions, approvals, action log."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum

from ..core.ids import new_id
from ..core.time import now_utc


class DecisionKind(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    REQUIRE_APPROVAL = "require_approval"


@dataclass
class PolicyDecision:
    kind: DecisionKind
    action: str = ""
    reasons: list = field(default_factory=list)
    risk_level: str = "low"
    decided_at: object = field(default_factory=now_utc)

    def to_dict(self) -> dict:
        return {"kind": self.kind.value, "action": self.action,
                "reasons": self.reasons, "risk_level": self.risk_level}


@dataclass
class ApprovalRequest:
    action: str
    requested_by: str
    tenant_id: str
    snapshot_hash: str = ""
    payload: dict = field(default_factory=dict)
    status: str = "pending"     # pending|approved|rejected|expired|invalidated
    approver: str = ""
    reason: str = ""
    id: str = field(default_factory=lambda: new_id("approval"))
    created_at: object = field(default_factory=now_utc)
    decided_at: object = None


@dataclass
class ActionRecord:
    action: str
    tenant_id: str
    actor: str
    status: str = "executed"
    receipt_ref: str = ""
    at: object = field(default_factory=now_utc)
    id: str = field(default_factory=lambda: new_id("action"))
