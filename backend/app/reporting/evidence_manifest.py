"""Evidence manifest: every report lists the sources it was built from."""
from __future__ import annotations
import hashlib
import json
from dataclasses import dataclass, field

from ..core.ids import new_id
from ..core.time import now_utc


@dataclass
class ManifestEntry:
    kind: str
    ref: str
    detail: str = ""


@dataclass
class EvidenceManifest:
    report_kind: str
    entries: list = field(default_factory=list)
    fingerprint: str = ""
    generated_at: object = field(default_factory=now_utc)
    id: str = field(default_factory=lambda: new_id("manifest"))

    def seal(self) -> str:
        canonical = json.dumps(
            [{"kind": e.kind, "ref": e.ref, "detail": e.detail} for e in self.entries],
            sort_keys=True, ensure_ascii=False)
        self.fingerprint = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        return self.fingerprint


def build_manifest(report_kind: str, sources: list[dict]) -> EvidenceManifest:
    manifest = EvidenceManifest(report_kind=report_kind,
                                entries=[ManifestEntry(kind=str(s.get("kind", "")),
                                                       ref=str(s.get("ref", "")),
                                                       detail=str(s.get("detail", "")))
                                         for s in sources or []])
    manifest.seal()
    return manifest
