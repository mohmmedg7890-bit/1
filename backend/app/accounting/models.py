"""Accounting models: accounts, journal entries, periods, budgets."""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum

from ..core.ids import new_id
from ..core.money import ZERO, money


class AccountType(str, Enum):
    ASSET = "asset"
    LIABILITY = "liability"
    EQUITY = "equity"
    REVENUE = "revenue"
    EXPENSE = "expense"
    CONTRA = "contra"


@dataclass
class Account:
    code: str
    name: str
    type: AccountType
    tenant_id: str = ""
    parent_code: str = ""
    is_active: bool = True
    id: str = field(default_factory=lambda: new_id("acct"))

    def __post_init__(self):
        if isinstance(self.type, str):
            self.type = AccountType(self.type)


@dataclass
class JournalLine:
    account_code: str
    debit: Decimal = ZERO
    credit: Decimal = ZERO
    description: str = ""
    cost_center: str = ""
    counterparty: str = ""

    def __post_init__(self):
        self.debit = money(self.debit)
        self.credit = money(self.credit)
        if self.debit < 0 or self.credit < 0:
            raise ValueError("Journal line amounts must be non-negative; use the opposite side")
        if self.debit and self.credit:
            raise ValueError("A journal line cannot have both debit and credit")


@dataclass
class JournalEntry:
    tenant_id: str
    entry_date: object
    lines: list = field(default_factory=list)
    description: str = ""
    source_type: str = "manual"       # manual|invoice|payment|opening|adjustment|system
    source_key: str = ""              # idempotency key at the source document
    source_ref: str = ""
    status: str = "draft"             # draft|posted|reversed
    reverses_entry_id: str = ""
    reversed_by_entry_id: str = ""
    id: str = field(default_factory=lambda: new_id("je"))

    @property
    def total_debit(self) -> Decimal:
        return money(sum((l.debit for l in self.lines), ZERO))

    @property
    def total_credit(self) -> Decimal:
        return money(sum((l.credit for l in self.lines), ZERO))

    def is_balanced(self) -> bool:
        return bool(self.lines) and self.total_debit == self.total_credit and self.total_debit > 0


@dataclass
class AccountingPeriod:
    tenant_id: str
    period_start: object
    period_end: object
    status: str = "open"              # open|closed|reopened
    closed_by: str = ""
    reopen_reason: str = ""
    id: str = field(default_factory=lambda: new_id("period"))


@dataclass
class Budget:
    tenant_id: str
    account_code: str
    period_start: object
    period_end: object
    budgeted: Decimal = ZERO
    id: str = field(default_factory=lambda: new_id("budget"))

    def __post_init__(self):
        self.budgeted = money(self.budgeted)
