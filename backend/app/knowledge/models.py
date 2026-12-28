"""Knowledge sources and documents."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.ids import new_id


@dataclass
class KnowledgeSource:
    name: str
    kind: str                  # official|standard|vendor_doc|internal
    url: str = ""
    tier: int = 3              # 1=official regulator, 2=official standard, 3=other
    id: str = field(default_factory=lambda: new_id("ksrc"))


@dataclass
class KnowledgeDocument:
    source_id: str
    title: str
    content: str = ""
    effective_from: object = None
    effective_to: object = None
    supersedes: str = ""
    id: str = field(default_factory=lambda: new_id("kdoc"))
