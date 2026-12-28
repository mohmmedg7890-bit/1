"""Tax report packs: return summary + evidence manifest references."""
from __future__ import annotations

from ..core.money import money


def vat_report_pack(calculation, period_label: str, evidence_refs: list | None = None) -> dict:
    return {"kind": "vat_return_pack", "period": period_label,
            "net_vat_due": str(money(calculation.net_vat_due)),
            "output_vat": str(money(calculation.output_vat)),
            "deductible_input_vat": str(money(calculation.deductible_input_vat)),
            "evidence_refs": list(evidence_refs or []),
            "filing_note": "Prepared by system; filed manually via ZATCA portal after human approval."}
