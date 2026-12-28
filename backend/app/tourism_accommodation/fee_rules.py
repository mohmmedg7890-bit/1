"""Dated tourism fee rules: source-backed and approved, or nothing.

Mirrors the tax rules registry discipline (spec rule 8): a fee with no
verified legal basis returns \u00abيحتاج تحققاً\u00bb — never an invented charge."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.errors import NeedsVerificationError, ValidationAppError
from ..core.ids import new_id


@dataclass
class FeeRule:
    facility_category: str
    basis: str                      # per_night_unit | pct_accommodation_revenue | flat_monthly
    params: dict = field(default_factory=dict)
    source_ref: str = ""
    approved: bool = False
    approved_by: str = ""
    effective_from: object = None
    effective_to: object = None
    id: str = field(default_factory=lambda: new_id("feerule"))


class FeeRulesRegistry:
    def __init__(self):
        self.rules: list[FeeRule] = []

    def add(self, rule: FeeRule) -> FeeRule:
        if not rule.source_ref:
            raise ValidationAppError("Fee rules require an official source reference",
                                     "قواعد الرسوم تتطلب مرجع مصدر رسمي")
        self.rules.append(rule)
        return rule

    def approve(self, rule_id: str, approver: str) -> FeeRule:
        for rule in self.rules:
            if rule.id == rule_id:
                rule.approved = True
                rule.approved_by = approver
                return rule
        from ..core.errors import NotFoundError
        raise NotFoundError(f"Fee rule not found: {rule_id}")

    def active_rule(self, facility_category: str, as_of) -> FeeRule:
        candidates = [r for r in self.rules
                      if r.facility_category == facility_category and r.approved
                      and (r.effective_from is None or str(r.effective_from) <= str(as_of))
                      and (r.effective_to is None or str(as_of) <= str(r.effective_to))]
        if not candidates:
            raise NeedsVerificationError(
                f"No approved fee rule for category {facility_category!r} at {as_of}",
                f"لا قاعدة رسوم معتمدة لفئة {facility_category} — يحتاج تحققاً")
        return sorted(candidates, key=lambda r: str(r.effective_from or ""))[-1]
