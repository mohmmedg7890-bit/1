"""Versioned tax rules with official source + effective dates.

A rule may only drive financial calculations once it is source-backed
AND approved by a reviewer (`approved=True`). Anything else raises
NeedsVerificationError — the system says \u00abيحتاج تحققاً\u00bb instead of
inventing a rate (spec rule 8)."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.errors import NeedsVerificationError, ValidationAppError
from ..core.ids import new_id


@dataclass
class TaxRule:
    topic: str                     # e.g. "vat_standard_rate", "rett_rate"
    params: dict = field(default_factory=dict)
    source_ref: str = ""           # official publication reference/URL
    effective_from: object = None
    effective_to: object = None
    approved: bool = False
    approved_by: str = ""
    version: str = "1"
    id: str = field(default_factory=lambda: new_id("taxrule"))


class RulesRegistry:
    def __init__(self):
        self.rules: list[TaxRule] = []

    def add(self, rule: TaxRule) -> TaxRule:
        if not rule.source_ref:
            raise ValidationAppError("Tax rules require an official source reference",
                                     "قواعد الضريبة تتطلب مرجع مصدر رسمي")
        self.rules.append(rule)
        return rule

    def approve(self, rule_id: str, approver: str) -> TaxRule:
        for rule in self.rules:
            if rule.id == rule_id:
                rule.approved = True
                rule.approved_by = approver
                return rule
        from ..core.errors import NotFoundError
        raise NotFoundError(f"Tax rule not found: {rule_id}")

    def active_rule(self, topic: str, as_of) -> TaxRule:
        candidates = [r for r in self.rules
                      if r.topic == topic and r.approved
                      and (r.effective_from is None or str(r.effective_from) <= str(as_of))
                      and (r.effective_to is None or str(as_of) <= str(r.effective_to))]
        if not candidates:
            raise NeedsVerificationError(
                f"No approved, in-force tax rule for {topic!r} at {as_of}",
                f"لا توجد قاعدة ضريبية معتمدة وسارية لـ {topic} — يحتاج تحققاً")
        return sorted(candidates, key=lambda r: str(r.effective_from or ""))[-1]
