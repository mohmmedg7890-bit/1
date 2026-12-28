"""Standards mapping: link internal accounts/policies to standard references."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.ids import new_id


@dataclass
class StandardMapping:
    internal_ref: str
    standard: str        # e.g. IFRS, SOCPA, USALI
    standard_ref: str
    basis: str = ""      # why this mapping applies
    id: str = field(default_factory=lambda: new_id("map"))


class StandardsMap:
    def __init__(self):
        self.mappings: dict[str, StandardMapping] = {}

    def add(self, mapping: StandardMapping) -> StandardMapping:
        self.mappings[mapping.id] = mapping
        return mapping

    def for_ref(self, internal_ref: str) -> list[StandardMapping]:
        return [m for m in self.mappings.values() if m.internal_ref == str(internal_ref)]
