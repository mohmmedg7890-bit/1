"""Extended VAT engine: core calculation (abu_ali_tax) + reverse-charge
and partial-exemption adjustments, with every adjustment itemised."""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal

from ..core.money import ZERO, money
from .input_eligibility import deductible_input


@dataclass
class ExtendedCalculation:
    core: object                       # abu_ali_tax TaxCalculation
    reverse_charge_output_vat: Decimal = ZERO
    reverse_charge_input_vat: Decimal = ZERO
    partial_exemption_ratio: Decimal | None = None
    deductible_after_pro_rata: Decimal = ZERO
    net_vat_due: Decimal = ZERO
    adjustments: list = field(default_factory=list)

    def to_dict(self) -> dict:
        base = self.core.to_dict()
        base.update({
            "reverse_charge_output_vat": str(self.reverse_charge_output_vat),
            "reverse_charge_input_vat": str(self.reverse_charge_input_vat),
            "partial_exemption_ratio": str(self.partial_exemption_ratio) if self.partial_exemption_ratio is not None else None,
            "deductible_after_pro_rata": str(self.deductible_after_pro_rata),
            "net_vat_due_extended": str(self.net_vat_due),
            "adjustments": self.adjustments,
        })
        return base


def calculate_extended(invoices, period_start, period_end, *,
                       reverse_charge_items: list[dict] | None = None,
                       partial_exemption: dict | None = None,
                       standard_rate: Decimal = Decimal("0.15")) -> ExtendedCalculation:
    from abu_ali_tax.engine import EngineConfig, calculate_tax_period

    core = calculate_tax_period(invoices, period_start, period_end,
                                EngineConfig(standard_rate=standard_rate))
    rc_output = ZERO
    rc_input = ZERO
    adjustments = []
    for item in reverse_charge_items or []:
        vat = money(money(item.get("net_amount", 0)) * Decimal(str(item.get("rate", standard_rate))))
        rc_output = money(rc_output + vat)
        # input is deductible only if the business makes taxable supplies;
        # that determination stays with input_eligibility/pro-rata below.
        rc_input = money(rc_input + vat)
        adjustments.append({"type": "reverse_charge", "ref": item.get("reference", ""),
                            "net": str(money(item.get("net_amount", 0))), "vat": str(vat)})
    output_total = money(core.output_vat + rc_output)
    deductible = money(core.deductible_input_vat + rc_input)
    ratio = None
    if partial_exemption:
        result = deductible_input(deductible,
                                  partial_exemption.get("taxable_supplies", 0),
                                  partial_exemption.get("exempt_supplies", 0),
                                  method=partial_exemption.get("method", "pro_rata"))
        deductible = result["deductible"]
        ratio = result["ratio"]
        adjustments.append({"type": "partial_exemption", "ratio": str(ratio),
                            "deductible_after": str(deductible)})
    return ExtendedCalculation(core=core, reverse_charge_output_vat=rc_output,
                               reverse_charge_input_vat=rc_input,
                               partial_exemption_ratio=ratio,
                               deductible_after_pro_rata=deductible,
                               net_vat_due=money(output_total - deductible),
                               adjustments=adjustments)
