"""Report registry: templates are versioned and source-backed."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.errors import NeedsVerificationError, NotFoundError
from ..core.ids import new_id


@dataclass
class ReportTemplate:
    code: str
    title: str
    module: str
    version: str = "1.0"
    verified: bool = False     # verified against the official/approved shape
    source_ref: str = ""
    id: str = field(default_factory=lambda: new_id("tpl"))


class ReportRegistry:
    def __init__(self):
        self.templates: dict[str, ReportTemplate] = {}

    def register(self, template: ReportTemplate) -> ReportTemplate:
        self.templates[template.code] = template
        return template

    def get(self, code: str) -> ReportTemplate:
        template = self.templates.get(code)
        if template is None:
            raise NotFoundError(f"Report template not found: {code}")
        return template

    def require_verified(self, code: str) -> ReportTemplate:
        template = self.get(code)
        if not template.verified:
            raise NeedsVerificationError(
                f"Report template {code} is not verified against its approved shape",
                "قالب التقرير غير موثّق بعد — يحتاج تحققاً")
        return template
