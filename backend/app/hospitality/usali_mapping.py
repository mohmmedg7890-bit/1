"""USALI departmental mapping (applicability depends on property/accounting basis)."""
from __future__ import annotations

_USALI = {
    "4010": "rooms_revenue",
    "4020": "food_beverage_revenue",
    "5010": "rooms_expense_or_property_specific",
    "5020": "marketing_ota_commissions",
    "5100": "undistributed_admin_general_or_fixed_charges",
    "5200": "fixed_charges_finance",
}


def department_for(account_code: str) -> str:
    code = str(account_code)
    if code in _USALI:
        return _USALI[code]
    if code.startswith("4"):
        return "other_revenue"
    if code.startswith("5"):
        return "undistributed_or_other_expense"
    return "balance_sheet_or_unmapped"


def map_trial_balance(balances: dict) -> dict[str, dict]:
    grouped: dict[str, dict] = {}
    for code, balance in (balances or {}).items():
        dept = department_for(code)
        bucket = grouped.setdefault(dept, {"accounts": [], "balance": 0})
        bucket["accounts"].append(code)
        bucket["balance"] = bucket["balance"] + float(balance) if not hasattr(balance, "quantize") else bucket["balance"] + balance
    return grouped
