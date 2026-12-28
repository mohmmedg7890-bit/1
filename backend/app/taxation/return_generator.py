"""Return generation from an extended calculation (versioned template).

Line codes mirror the engine output. The template version is recorded on
every generated return and MUST be re-verified against the official form
version in force before filing (docs/TAX_RULES.md)."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import money
from .models import ReturnVersion

TEMPLATE_VERSION_GENERIC = "VAT-GENERIC-V1"


def generate_return(taxpayer_id: str, period_key: str, extended_calc,
                    template_version: str = TEMPLATE_VERSION_GENERIC,
                    version_no: int = 1) -> ReturnVersion:
    core = extended_calc.core
    lines = {
        "sales_taxable_net": str(core.sales_net_taxable),
        "sales_taxable_vat": str(core.sales_vat_taxable),
        "sales_zero_rated_net": str(core.sales_net_zero_rated),
        "sales_exempt_net": str(core.sales_net_exempt),
        "output_vat_total": str(money(core.output_vat + extended_calc.reverse_charge_output_vat)),
        "reverse_charge_vat": str(extended_calc.reverse_charge_output_vat),
        "input_vat_deductible": str(extended_calc.deductible_after_pro_rata),
        "net_vat_due": str(extended_calc.net_vat_due),
    }
    return ReturnVersion(taxpayer_id=taxpayer_id, period_key=period_key,
                         version_no=version_no, status="draft", lines=lines,
                         net_vat_due=money(extended_calc.net_vat_due),
                         template_version=template_version)
