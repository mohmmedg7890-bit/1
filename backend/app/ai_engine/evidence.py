"""Evidence bundles: every result must be traceable to sources."""
from __future__ import annotations
from dataclasses import dataclass, field

from .redaction import redact_text


@dataclass
class Evidence:
    source_type: str        # ledger | invoice | document | bank | web | rule | user_input
    source_ref: str         # document id / journal id / URL / rule id
    excerpt: str = ""
    retrieved_at: object = None

    def to_dict(self) -> dict:
        return {"source_type": self.source_type, "source_ref": self.source_ref,
                "excerpt": redact_text(self.excerpt)[:300]}


@dataclass
class EvidenceBundle:
    items: list = field(default_factory=list)

    def add(self, evidence: Evidence) -> Evidence:
        self.items.append(evidence)
        return evidence

    def has_sources(self) -> bool:
        return len(self.items) > 0

    def refs(self) -> list[str]:
        return [e.source_ref for e in self.items]

    def verify_complete(self) -> bool:
        return all(e.source_ref.strip() for e in self.items)
