"""Reconcile the tax engine result with ledger VAT accounts."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def reconcile(extended_calc, ledger_balances: dict, *,
              output_account: str = "2100", input_account: str = "1150") -> dict:
    """ledger_balances: account_code -> signed balance (debit positive).
    Output VAT payable should match engine output (credit balance => negative)."""
    findings = []
    core = extended_calc.core
    expected_output = money(core.output_vat + extended_calc.reverse_charge_output_vat)
    ledger_output = money(-money(ledger_balances.get(output_account, ZERO)))  # credit -> positive payable
    if expected_output != ledger_output:
        findings.append({"code": "OUTPUT_VAT_LEDGER_DIFF",
                         "engine": str(expected_output), "ledger": str(ledger_output),
                         "difference": str(money(expected_output - ledger_output))})
    expected_input = money(extended_calc.deductible_after_pro_rata)
    ledger_input = money(ledger_balances.get(input_account, ZERO))
    if expected_input != ledger_input:
        findings.append({"code": "INPUT_VAT_LEDGER_DIFF",
                         "engine_deductible": str(expected_input), "ledger": str(ledger_input),
                         "difference": str(money(expected_input - ledger_input))})
    return {"matched": not findings, "findings": findings,
            "note": "Differences are findings for the reviewer — never auto-adjusted."}
