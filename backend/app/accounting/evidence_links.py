"""Link journal entries to their source documents; report completeness."""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class EvidenceLink:
    entry_id: str
    tenant_id: str
    source_type: str = ""
    source_ref: str = ""


class EvidenceLinkStore:
    def __init__(self):
        self.links: list[EvidenceLink] = []

    def link(self, tenant_id, entry_id, source_type, source_ref) -> EvidenceLink:
        link = EvidenceLink(entry_id=str(entry_id), tenant_id=str(tenant_id),
                            source_type=source_type, source_ref=str(source_ref))
        self.links.append(link)
        return link

    def for_entry(self, tenant_id: str, entry_id: str) -> list[EvidenceLink]:
        return [l for l in self.links if l.tenant_id == str(tenant_id) and l.entry_id == str(entry_id)]

    def completeness(self, tenant_id: str, entry_ids: list[str]) -> dict:
        linked = {l.entry_id for l in self.links if l.tenant_id == str(tenant_id)}
        missing = [eid for eid in entry_ids or [] if eid not in linked]
        return {"total": len(entry_ids or []), "linked": len(entry_ids or []) - len(missing),
                "missing_entry_ids": missing, "complete": not missing}
