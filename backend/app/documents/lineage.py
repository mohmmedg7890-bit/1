"""Document lineage: every derived record points back to its source document."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.ids import new_id
from ..core.time import now_utc


@dataclass
class LineageEntry:
    tenant_id: str
    document_id: str
    derived_kind: str       # journal|invoice|return|report|export
    derived_id: str
    note: str = ""
    id: str = field(default_factory=lambda: new_id("lineage"))
    created_at: object = field(default_factory=now_utc)


class LineageRegistry:
    def __init__(self):
        self.entries: dict[tuple[str, str], LineageEntry] = {}

    def record(self, tenant_id, document_id, derived_kind, derived_id, note="") -> LineageEntry:
        entry = LineageEntry(tenant_id=str(tenant_id), document_id=str(document_id),
                             derived_kind=str(derived_kind), derived_id=str(derived_id), note=note)
        self.entries[(str(tenant_id), entry.id)] = entry
        return entry

    def for_document(self, tenant_id: str, document_id: str) -> list[LineageEntry]:
        return [e for e in self.entries.values()
                if e.tenant_id == str(tenant_id) and e.document_id == str(document_id)]
