"""Accounting API contracts (framework-free)."""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal

from ..core.money import ZERO, money


@dataclass
class JournalLineInput:
    account_code: str
    debit: Decimal = ZERO
    credit: Decimal = ZERO
    description: str = ""

    def validate(self) -> list[str]:
        errors = []
        if not self.account_code:
            errors.append("account_code required")
        if self.debit and self.credit:
            errors.append("line cannot have both debit and credit")
        return errors


@dataclass
class JournalEntryInput:
    tenant_id: str
    entry_date: object
    lines: list = field(default_factory=list)
    description: str = ""
    source_key: str = ""

    def validate(self) -> list[str]:
        errors = []
        if not self.tenant_id:
            errors.append("tenant_id required")
        if not self.lines:
            errors.append("at least one line required")
        for line in self.lines:
            errors.extend(line.validate())
        debits = sum((money(l.debit) for l in self.lines), ZERO)
        credits = sum((money(l.credit) for l in self.lines), ZERO)
        if debits != credits:
            errors.append(f"entry not balanced: debits {debits} != credits {credits}")
        return errors
