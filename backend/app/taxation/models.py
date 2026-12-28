"""Taxpayer, registrations, periods and return versions."""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum

from ..core.ids import new_id
from ..core.money import ZERO


class TaxpayerKind(str, Enum):
    COMPANY = "company"
    INDIVIDUAL = "individual"
    TAX_GROUP = "tax_group"


@dataclass
class Taxpayer:
    legal_name: str
    kind: TaxpayerKind = TaxpayerKind.COMPANY
    vat_number: str = ""
    tenant_id: str = ""
    id: str = field(default_factory=lambda: new_id("taxpayer"))

    def __post_init__(self):
        if isinstance(self.kind, str):
            self.kind = TaxpayerKind(self.kind)


@dataclass
class TaxRegistration:
    taxpayer_id: str
    tax_type: str = "vat"          # vat|zakat|withholding|rett
    status: str = "active"         # active|suspended|cancelled
    effective_from: object = None
    id: str = field(default_factory=lambda: new_id("taxreg"))


@dataclass
class TaxPeriodRecord:
    taxpayer_id: str
    period_start: object
    period_end: object
    frequency: str = "monthly"     # monthly|quarterly
    filing_due_date: object = None
    payment_due_date: object = None
    id: str = field(default_factory=lambda: new_id("taxperiod"))


@dataclass
class ReturnVersion:
    taxpayer_id: str
    period_key: str
    version_no: int
    status: str = "draft"          # draft|approved|filed|superseded
    lines: dict = field(default_factory=dict)
    net_vat_due: Decimal = ZERO
    template_version: str = ""
    supersedes_version: int | None = None
    filing_reference: str = ""
    receipt_reference: str = ""
    id: str = field(default_factory=lambda: new_id("taxret"))
