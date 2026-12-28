"""Knowledge review workflow: drafts need reviewer approval before use."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.errors import InvalidTransitionError, NotFoundError
from ..core.ids import new_id
from ..core.state_machine import StateMachine

_MACHINE = StateMachine({
    "draft": {"in_review"},
    "in_review": {"approved", "rejected"},
    "approved": set(),
    "rejected": {"draft"},
}, initial="draft")


@dataclass
class KnowledgeItem:
    title: str
    content: str = ""
    status: str = "draft"
    id: str = field(default_factory=lambda: new_id("kitem"))


class KnowledgeReview:
    def __init__(self):
        self.items: dict[str, KnowledgeItem] = {}

    def add(self, item: KnowledgeItem) -> KnowledgeItem:
        self.items[item.id] = item
        return item

    def transition(self, item_id: str, target: str) -> KnowledgeItem:
        item = self.items.get(item_id)
        if item is None:
            raise NotFoundError(f"Knowledge item not found: {item_id}")
        _MACHINE.move(item, target, field="status")
        return item

    def usable(self) -> list[KnowledgeItem]:
        return [i for i in self.items.values() if i.status == "approved"]
