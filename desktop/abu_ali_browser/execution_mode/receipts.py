"""Execution receipts: proof of what ran, when, and under whose approval."""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field


@dataclass
class Receipt:
    plan_hash: str
    kind: str
    actor: str
    outcome: str
    detail: dict = field(default_factory=dict)
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    at: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return {"id": self.id, "plan_hash": self.plan_hash, "kind": self.kind,
                "actor": self.actor, "outcome": self.outcome,
                "detail": self.detail, "at": self.at}


class ReceiptStore:
    def __init__(self):
        self.receipts: dict[str, Receipt] = {}

    def record(self, plan_hash: str, kind: str, actor: str, outcome: str, detail: dict | None = None) -> Receipt:
        receipt = Receipt(plan_hash=plan_hash, kind=kind, actor=actor,
                          outcome=outcome, detail=dict(detail or {}))
        self.receipts[receipt.id] = receipt
        return receipt

    def list(self, kind: str | None = None) -> list[Receipt]:
        return [r for r in self.receipts.values() if kind is None or r.kind == kind]
