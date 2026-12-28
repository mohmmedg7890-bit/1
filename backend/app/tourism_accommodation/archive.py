"""Tourism archive: versioned packages with hash fingerprints."""
from __future__ import annotations
import hashlib
import json
from dataclasses import dataclass, field

from ..core.ids import new_id
from ..core.time import now_utc


@dataclass
class ArchivePackage:
    facility_id: str
    month: str
    payload: dict = field(default_factory=dict)
    version: int = 1
    fingerprint: str = ""
    id: str = field(default_factory=lambda: new_id("archive"))
    archived_at: object = field(default_factory=now_utc)


def fingerprint(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class TourismArchive:
    def __init__(self):
        self.packages: list[ArchivePackage] = []

    def archive(self, facility_id: str, month: str, payload: dict) -> ArchivePackage:
        version = 1 + sum(1 for p in self.packages
                          if p.facility_id == str(facility_id) and p.month == str(month))
        package = ArchivePackage(facility_id=str(facility_id), month=str(month),
                                 payload=dict(payload), version=version,
                                 fingerprint=fingerprint(payload))
        self.packages.append(package)
        return package
