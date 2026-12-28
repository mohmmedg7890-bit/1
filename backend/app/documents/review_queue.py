"""Human review queue: extracted data enters the ledger only after approval."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.errors import NotFoundError
from ..core.ids import new_id


@dataclass
class ReviewItem:
    tenant_id: str
    document_id: str
    payload: dict = field(default_factory=dict)
    status: str = "pending"   # pending|approved|rejected
    reviewed_by: str = ""
    id: str = field(default_factory=lambda: new_id("review"))


class ReviewQueue:
    def __init__(self):
        self.items: dict[tuple[str, str], ReviewItem] = {}

    def enqueue(self, tenant_id: str, document_id: str, payload: dict) -> ReviewItem:
        item = ReviewItem(tenant_id=str(tenant_id), document_id=str(document_id), payload=dict(payload))
        self.items[(str(tenant_id), item.id)] = item
        return item

    def pending(self, tenant_id: str) -> list[ReviewItem]:
        return [i for (t, _), i in self.items.items() if t == str(tenant_id) and i.status == "pending"]

    def decide(self, tenant_id: str, item_id: str, approve: bool, reviewer: str) -> ReviewItem:
        item = self.items.get((str(tenant_id), str(item_id)))
        if item is None:
            raise NotFoundError(f"Review item not found: {item_id}")
        if item.status != "pending":
            from ..core.errors import ConflictError
            raise ConflictError(f"Review item already decided: {item.status}")
        item.status = "approved" if approve else "rejected"
        item.reviewed_by = reviewer
        return item
