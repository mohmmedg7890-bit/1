"""Core domain models for the Abu Ali AI VAT (ضريبة القيمة المضافة) cycle.

Money is always :class:`decimal.Decimal` (never float) and is quantized to
halalas (2 decimal places, ``ROUND_HALF_UP``) — a tax engine must not inherit
binary floating-point error.

Classifications (تصنيفات التوريد):
- ``TAXABLE``     خاضعة للضريبة — VAT charged at the standard rate (15%).
- ``ZERO_RATED``  خاضعة بنسبة صفر — e.g. exports; VAT = 0 but input VAT on
  related purchases remains deductible.
- ``EXEMPT``      معفاة — e.g. certain financial services; no VAT charged and
  input VAT on related purchases is *not* deductible.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def money(value) -> Decimal:
    """Coerce ``value`` to a 2dp Decimal. Accepts str/int/Decimal/float."""
    if isinstance(value, Decimal):
        d = value
    elif value is None or value == "":
        d = ZERO
    else:
        d = Decimal(str(value).replace(",", "").replace("٬", "").strip())
    return d.quantize(CENT, rounding=ROUND_HALF_UP)


class Direction(str, Enum):
    SALES = "sales"
    PURCHASES = "purchases"


class DocType(str, Enum):
    INVOICE = "invoice"
    CREDIT_NOTE = "credit_note"
    DEBIT_NOTE = "debit_note"


class Classification(str, Enum):
    TAXABLE = "taxable"
    EXEMPT = "exempt"
    ZERO_RATED = "zero_rated"


class Severity(str, Enum):
    ERROR = "error"      # blocks approval unless explicitly overridden (logged)
    WARNING = "warning"  # visible to the reviewer, does not block


class ReturnStatus(str, Enum):
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    FILED = "filed"
    ARCHIVED = "archived"


#: tax_code (from the accounting system) -> (classification, VAT rate)
TAX_CODE_MAP: dict[str, tuple[Classification, Decimal]] = {
    "STD15": (Classification.TAXABLE, Decimal("0.15")),
    "STANDARD": (Classification.TAXABLE, Decimal("0.15")),
    "TAXABLE15": (Classification.TAXABLE, Decimal("0.15")),
    "EXP0": (Classification.ZERO_RATED, Decimal("0")),
    "EXPORT": (Classification.ZERO_RATED, Decimal("0")),
    "ZERO": (Classification.ZERO_RATED, Decimal("0")),
    "ZERO_RATED": (Classification.ZERO_RATED, Decimal("0")),
    "EXEMPT": (Classification.EXEMPT, Decimal("0")),
    "EXEMPT_FIN": (Classification.EXEMPT, Decimal("0")),
}

CLASSIFICATION_LABELS_AR = {
    Classification.TAXABLE: "خاضعة للضريبة",
    Classification.EXEMPT: "معفاة",
    Classification.ZERO_RATED: "خاضعة بنسبة صفر",
}


@dataclass(frozen=True)
class Finding:
    """A single risk/anomaly detected by the engine (مرحلة التدقيق)."""

    code: str
    severity: Severity
    message: str
    invoice_number: str | None = None

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "severity": self.severity.value,
            "message": self.message,
            "invoice_number": self.invoice_number,
        }


@dataclass
class Invoice:
    """One sales or purchase document (invoice / credit note)."""

    invoice_number: str
    direction: Direction
    invoice_date: date
    counterparty_name: str = ""
    counterparty_vat_number: str | None = None
    net_amount: Decimal = ZERO          # amount before VAT (always >= 0)
    vat_amount: Decimal = ZERO          # VAT charged on this document (>= 0)
    total_amount: Decimal | None = None  # computed as net + vat when omitted
    tax_code: str | None = None
    classification: Classification | None = None  # explicit override wins
    doc_type: DocType = DocType.INVOICE
    currency: str = "SAR"
    fatoora_uuid: str | None = None     # ZATCA FATOORA invoice UUID, if any

    def __post_init__(self) -> None:
        self.invoice_number = str(self.invoice_number).strip()
        self.net_amount = money(self.net_amount)
        self.vat_amount = money(self.vat_amount)
        self.total_amount = (
            money(self.net_amount + self.vat_amount)
            if self.total_amount is None
            else money(self.total_amount)
        )
        if isinstance(self.direction, str):
            self.direction = Direction(self.direction.lower())
        if isinstance(self.doc_type, str):
            self.doc_type = DocType(self.doc_type.lower())
        if isinstance(self.classification, str):
            self.classification = Classification(self.classification.lower())
        if self.counterparty_vat_number is not None:
            self.counterparty_vat_number = str(self.counterparty_vat_number).strip() or None

    # -- classification ----------------------------------------------------
    def resolve_classification(self) -> tuple[Classification, Decimal, bool]:
        """Return (classification, vat_rate, tax_code_was_known)."""
        if self.classification is not None:
            rate = Decimal("0.15") if self.classification is Classification.TAXABLE else Decimal("0")
            return self.classification, rate, True
        if self.tax_code:
            hit = TAX_CODE_MAP.get(self.tax_code.strip().upper())
            if hit:
                return hit[0], hit[1], True
            return Classification.TAXABLE, Decimal("0.15"), False
        return Classification.TAXABLE, Decimal("0.15"), True

    # -- signed amounts (credit notes reduce the totals) -------------------
    @property
    def sign(self) -> int:
        return -1 if self.doc_type is DocType.CREDIT_NOTE else 1

    @property
    def signed_net(self) -> Decimal:
        return money(self.net_amount * self.sign)

    @property
    def signed_vat(self) -> Decimal:
        return money(self.vat_amount * self.sign)

    @property
    def signed_total(self) -> Decimal:
        return money(self.total_amount * self.sign)

    def to_dict(self) -> dict:
        cls, rate, _ = self.resolve_classification()
        return {
            "invoice_number": self.invoice_number,
            "direction": self.direction.value,
            "doc_type": self.doc_type.value,
            "date": self.invoice_date.isoformat(),
            "counterparty_name": self.counterparty_name,
            "counterparty_vat_number": self.counterparty_vat_number,
            "net_amount": str(self.net_amount),
            "vat_amount": str(self.vat_amount),
            "total_amount": str(self.total_amount),
            "signed_net": str(self.signed_net),
            "signed_vat": str(self.signed_vat),
            "signed_total": str(self.signed_total),
            "tax_code": self.tax_code,
            "classification": cls.value,
            "vat_rate": str(rate),
            "currency": self.currency,
            "fatoora_uuid": self.fatoora_uuid,
        }


@dataclass
class BankTransaction:
    """One bank-statement line, used for account reconciliation (مطابقة)."""

    txn_date: date
    description: str = ""
    amount: Decimal = ZERO       # + incoming / - outgoing, as on statement
    reference: str | None = None
    balance_after: Decimal | None = None

    def __post_init__(self) -> None:
        self.amount = money(self.amount)
        if self.balance_after is not None:
            self.balance_after = money(self.balance_after)
