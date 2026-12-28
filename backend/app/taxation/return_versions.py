"""Return version chain: originals are immutable; amendments link back."""
from __future__ import annotations

from ..core.errors import ConflictError
from .models import ReturnVersion


class ReturnVersionStore:
    def __init__(self):
        self.versions: list[ReturnVersion] = []

    def add_initial(self, version: ReturnVersion) -> ReturnVersion:
        if any(v.taxpayer_id == version.taxpayer_id and v.period_key == version.period_key
               for v in self.versions):
            raise ConflictError("A return already exists for this period; use create_amended()")
        self.versions.append(version)
        return version

    def create_amended(self, previous: ReturnVersion, new_lines: dict,
                       template_version: str = "") -> ReturnVersion:
        if previous.status == "filed":
            raise ConflictError("A filed return can only be amended via the official amendment channel; "
                                "locally it is superseded only after the amendment is filed.")
        amended = ReturnVersion(
            taxpayer_id=previous.taxpayer_id, period_key=previous.period_key,
            version_no=previous.version_no + 1, status="draft",
            lines=dict(new_lines), net_vat_due=previous.net_vat_due,
            template_version=template_version or previous.template_version,
            supersedes_version=previous.version_no)
        previous.status = "superseded"
        self.versions.append(amended)
        return amended

    def chain(self, taxpayer_id: str, period_key: str) -> list[ReturnVersion]:
        return sorted([v for v in self.versions
                       if v.taxpayer_id == taxpayer_id and v.period_key == period_key],
                      key=lambda v: v.version_no)
