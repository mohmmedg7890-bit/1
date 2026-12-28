"""Phase 2 — processing & calculation (المعالجة والاحتساب).

Core equation of the VAT return::

    صافي الضريبة المستحقة = ضريبة المخرجات (output VAT on sales)
                           - ضريبة المدخلات القابلة للخصم (deductible input VAT)

Rules implemented (conservative defaults, see :class:`EngineConfig`):
- Every invoice is classified taxable / zero-rated / exempt.
- Zero-rated sales charge 0% VAT but do not block input-VAT deduction.
- Exempt purchases do not generate deductible input VAT.
- Purchase input VAT is **not** deducted when the supplier VAT number is
  missing/invalid (until resolved) — claiming it anyway is a common cause
  of penalties. Override via ``exclude_input_vat_without_valid_vat_number``.
- Credit notes reduce output/input VAT (signed amounts).
- Duplicates (same direction + number + counterparty) are flagged and the
  later copy is excluded from totals so it cannot double-count.
- Documents outside the period are excluded and counted, never silently
  dropped without a number in the report.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from .models import Classification, Direction, DocType, Finding, Invoice, Severity, ZERO, money
from .validation import normalize_sa_vat_number, validate_sa_vat_number

CREDIT = "credit_carryforward"  # net_vat_due < 0 means input VAT exceeds output


@dataclass(frozen=True)
class EngineConfig:
    standard_rate: Decimal = Decimal("0.15")
    amount_tolerance: Decimal = Decimal("0.01")
    exclude_input_vat_without_valid_vat_number: bool = True


@dataclass
class TaxCalculation:
    period_start: date
    period_end: date
    # sales breakdown (signed, i.e. after credit notes)
    sales_net_taxable: Decimal = ZERO
    sales_vat_taxable: Decimal = ZERO
    sales_net_zero_rated: Decimal = ZERO
    sales_vat_zero_rated: Decimal = ZERO
    sales_net_exempt: Decimal = ZERO
    # purchases breakdown (signed)
    purchases_net_deductible: Decimal = ZERO
    purchases_vat_deductible: Decimal = ZERO
    purchases_net_non_deductible: Decimal = ZERO
    purchases_vat_non_deductible: Decimal = ZERO
    # headline figures
    output_vat: Decimal = ZERO
    deductible_input_vat: Decimal = ZERO
    net_vat_due: Decimal = ZERO  # >0 payable to ZATCA; <0 credit carried forward
    findings: list[Finding] = field(default_factory=list)
    included_invoice_numbers: list[str] = field(default_factory=list)
    excluded_out_of_period: int = 0
    excluded_duplicates: int = 0

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.severity is Severity.ERROR]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.severity is Severity.WARNING]

    def to_dict(self) -> dict:
        return {
            "period_start": self.period_start.isoformat(),
            "period_end": self.period_end.isoformat(),
            "sales_net_taxable": str(self.sales_net_taxable),
            "sales_vat_taxable": str(self.sales_vat_taxable),
            "sales_net_zero_rated": str(self.sales_net_zero_rated),
            "sales_vat_zero_rated": str(self.sales_vat_zero_rated),
            "sales_net_exempt": str(self.sales_net_exempt),
            "purchases_net_deductible": str(self.purchases_net_deductible),
            "purchases_vat_deductible": str(self.purchases_vat_deductible),
            "purchases_net_non_deductible": str(self.purchases_net_non_deductible),
            "purchases_vat_non_deductible": str(self.purchases_vat_non_deductible),
            "output_vat": str(self.output_vat),
            "deductible_input_vat": str(self.deductible_input_vat),
            "net_vat_due": str(self.net_vat_due),
            "net_vat_due_meaning": "payable" if self.net_vat_due > 0 else (
                "zero" if self.net_vat_due == 0 else CREDIT),
            "included_invoices": len(self.included_invoice_numbers),
            "excluded_out_of_period": self.excluded_out_of_period,
            "excluded_duplicates": self.excluded_duplicates,
            "findings": [f.to_dict() for f in self.findings],
        }


def _check_invoice(inv: Invoice, cfg: EngineConfig, findings: list[Finding],
                   classification: Classification, rate: Decimal,
                   tax_code_known: bool) -> bool:
    """Append findings for one invoice. Return True if its VAT number is valid/present-ok."""
    num = inv.invoice_number

    if inv.tax_code and not tax_code_known and inv.classification is None:
        findings.append(Finding(
            "UNCLASSIFIED_TAX_CODE", Severity.ERROR,
            f"Tax code '{inv.tax_code}' is not in TAX_CODE_MAP; treated as taxable 15% until mapped.",
            num))

    if inv.doc_type is not DocType.CREDIT_NOTE and (inv.net_amount < 0 or inv.vat_amount < 0):
        findings.append(Finding(
            "NEGATIVE_AMOUNT", Severity.ERROR,
            "Negative amount on a non-credit-note document; use a credit note (إشعار دائن) instead.",
            num))
    if inv.doc_type is DocType.CREDIT_NOTE and (inv.net_amount < 0 or inv.vat_amount < 0):
        findings.append(Finding(
            "NEGATIVE_AMOUNT", Severity.ERROR,
            "Credit note amounts must be entered positive; the sign is applied by doc_type.",
            num))

    if abs((inv.net_amount + inv.vat_amount) - inv.total_amount) > cfg.amount_tolerance:
        findings.append(Finding(
            "AMOUNT_MISMATCH", Severity.ERROR,
            f"Net ({inv.net_amount}) + VAT ({inv.vat_amount}) != total ({inv.total_amount}).",
            num))

    expected_vat = money(inv.net_amount * rate)
    if abs(expected_vat - inv.vat_amount) > cfg.amount_tolerance:
        findings.append(Finding(
            "VAT_RATE_MISMATCH", Severity.WARNING,
            f"VAT {inv.vat_amount} does not match expected {expected_vat} "
            f"for {classification.value} at rate {rate} on net {inv.net_amount}.",
            num))

    # VAT-number checks. Sales to end consumers (simplified invoices) may
    # legitimately have no buyer VAT number → warning only. Purchases:
    # without a valid supplier VAT number we do not deduct input VAT.
    vat_ok = True
    if inv.counterparty_vat_number is None:
        vat_ok = False
        if inv.direction is Direction.PURCHASES:
            findings.append(Finding(
                "MISSING_VAT_NUMBER", Severity.ERROR,
                "Supplier VAT number missing; input VAT will NOT be deducted until resolved.",
                num))
        else:
            findings.append(Finding(
                "MISSING_VAT_NUMBER", Severity.WARNING,
                "Counterparty VAT number missing (acceptable for B2C simplified invoices).",
                num))
    else:
        result = validate_sa_vat_number(inv.counterparty_vat_number)
        if not result.valid:
            vat_ok = False
            findings.append(Finding(
                "INVALID_VAT_NUMBER", Severity.ERROR,
                f"VAT number '{inv.counterparty_vat_number}' invalid (format only, "
                f"BR-KSA-40): {'; '.join(result.errors)}. "
                "Verify registration on the ZATCA taxpayer lookup.",
                num))
    return vat_ok


def calculate_tax_period(
    invoices: list[Invoice],
    period_start: date,
    period_end: date,
    config: EngineConfig | None = None,
) -> TaxCalculation:
    cfg = config or EngineConfig()
    if period_end < period_start:
        raise ValueError("period_end must be >= period_start")

    calc = TaxCalculation(period_start=period_start, period_end=period_end)
    findings: list[Finding] = []

    in_period = [i for i in invoices if period_start <= i.invoice_date <= period_end]
    calc.excluded_out_of_period = len(invoices) - len(in_period)
    if calc.excluded_out_of_period:
        findings.append(Finding(
            "OUT_OF_PERIOD_DOCUMENTS", Severity.WARNING,
            f"{calc.excluded_out_of_period} document(s) fall outside the period and were excluded."))

    # Duplicate detection: same direction + number + counterparty identity.
    seen: dict[tuple, Invoice] = {}
    unique: list[Invoice] = []
    for inv in in_period:
        key = (inv.direction.value, inv.invoice_number.strip().lower(),
               normalize_sa_vat_number(inv.counterparty_vat_number)
               or inv.counterparty_name.strip().lower())
        if key in seen:
            calc.excluded_duplicates += 1
            findings.append(Finding(
                "DUPLICATE_INVOICE", Severity.ERROR,
                "Duplicate of an earlier document; excluded from totals to avoid double-counting.",
                inv.invoice_number))
            continue
        seen[key] = inv
        unique.append(inv)

    for inv in unique:
        classification, map_rate, known = inv.resolve_classification()
        # Respect a configured standard rate over the map's baked-in 15%.
        rate = cfg.standard_rate if classification is Classification.TAXABLE else Decimal("0")
        if classification is Classification.TAXABLE and map_rate not in (Decimal("0"), cfg.standard_rate):
            rate = map_rate
        vat_ok = _check_invoice(inv, cfg, findings, classification, rate, known)
        calc.included_invoice_numbers.append(inv.invoice_number)

        if inv.direction is Direction.SALES:
            if classification is Classification.TAXABLE:
                calc.sales_net_taxable += inv.signed_net
                calc.sales_vat_taxable += inv.signed_vat
            elif classification is Classification.ZERO_RATED:
                calc.sales_net_zero_rated += inv.signed_net
                calc.sales_vat_zero_rated += inv.signed_vat
            else:
                calc.sales_net_exempt += inv.signed_net
        else:  # purchases
            deductible = (
                classification is not Classification.EXEMPT
                and (vat_ok or not cfg.exclude_input_vat_without_valid_vat_number)
            )
            if deductible:
                calc.purchases_net_deductible += inv.signed_net
                calc.purchases_vat_deductible += inv.signed_vat
            else:
                calc.purchases_net_non_deductible += inv.signed_net
                calc.purchases_vat_non_deductible += inv.signed_vat

    calc.sales_net_taxable = money(calc.sales_net_taxable)
    calc.sales_vat_taxable = money(calc.sales_vat_taxable)
    calc.sales_net_zero_rated = money(calc.sales_net_zero_rated)
    calc.sales_vat_zero_rated = money(calc.sales_vat_zero_rated)
    calc.sales_net_exempt = money(calc.sales_net_exempt)
    calc.purchases_net_deductible = money(calc.purchases_net_deductible)
    calc.purchases_vat_deductible = money(calc.purchases_vat_deductible)
    calc.purchases_net_non_deductible = money(calc.purchases_net_non_deductible)
    calc.purchases_vat_non_deductible = money(calc.purchases_vat_non_deductible)

    calc.output_vat = money(calc.sales_vat_taxable + calc.sales_vat_zero_rated)
    calc.deductible_input_vat = money(calc.purchases_vat_deductible)
    calc.net_vat_due = money(calc.output_vat - calc.deductible_input_vat)
    calc.findings = findings
    return calc


def classification_counts(invoices: list[Invoice]) -> Counter:
    return Counter(inv.resolve_classification()[0].value for inv in invoices)
