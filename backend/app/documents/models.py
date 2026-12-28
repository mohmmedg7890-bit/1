"""Document records (metadata only; bytes live in storage)."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.ids import new_id
from ..core.time import now_utc


@dataclass
class DocumentRecord:
    tenant_id: str
    filename: str
    content_type: str = ""
    size_bytes: int = 0
    sha256: str = ""
    classification: str = "unclassified"   # invoice|receipt|contract|bank_statement|other
    status: str = "stored"                 # stored|in_review|approved|rejected|archived
    source: str = "upload"
    id: str = field(default_factory=lambda: new_id("doc"))
    uploaded_at: object = field(default_factory=now_utc)
    retention_until: object = None


@dataclass
class ExtractedField:
    name: str
    value: str
    confidence: float = 0.0
    source_ref: str = ""


@dataclass
class ImportBatch:
    tenant_id: str
    source: str
    document_ids: list = field(default_factory=list)
    accepted: int = 0
    rejected: int = 0
    id: str = field(default_factory=lambda: new_id("import"))
