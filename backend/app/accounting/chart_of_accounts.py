"""Chart of accounts templates by activity (hotel/commerce/services)."""
from __future__ import annotations

from .models import Account, AccountType


def _acct(code, name, typ, parent=""):
    return (code, name, typ, parent)


_COMMON = [
    _acct("1000", "Cash on hand", AccountType.ASSET),
    _acct("1100", "Bank accounts", AccountType.ASSET),
    _acct("1200", "Accounts receivable", AccountType.ASSET),
    _acct("1300", "Inventory", AccountType.ASSET),
    _acct("1400", "Prepaid expenses / deposits asset", AccountType.ASSET),
    _acct("1500", "Fixed assets", AccountType.ASSET),
    _acct("1510", "Accumulated depreciation", AccountType.CONTRA),
    _acct("2000", "Accounts payable", AccountType.LIABILITY),
    _acct("2100", "VAT payable (output net)", AccountType.LIABILITY),
    _acct("2200", "Accrued expenses", AccountType.LIABILITY),
    _acct("2300", "Deposits received (guest/tenant)", AccountType.LIABILITY),
    _acct("3000", "Capital", AccountType.EQUITY),
    _acct("3100", "Retained earnings", AccountType.EQUITY),
    _acct("4000", "Revenue", AccountType.REVENUE),
    _acct("5000", "Operating expenses", AccountType.EXPENSE),
    _acct("5100", "Depreciation expense", AccountType.EXPENSE),
    _acct("5200", "Finance costs", AccountType.EXPENSE),
]

_ACTIVITY_EXTRA = {
    "hotel": [
        _acct("4010", "Room revenue", AccountType.REVENUE, "4000"),
        _acct("4020", "Food & beverage revenue", AccountType.REVENUE, "4000"),
        _acct("5010", "Housekeeping expense", AccountType.EXPENSE, "5000"),
        _acct("5020", "OTA commissions", AccountType.EXPENSE, "5000"),
    ],
    "real_estate": [
        _acct("4010", "Rental income", AccountType.REVENUE, "4000"),
        _acct("5010", "Property maintenance", AccountType.EXPENSE, "5000"),
        _acct("1250", "Tenant receivables", AccountType.ASSET),
    ],
    "commerce": [
        _acct("4010", "Sales revenue", AccountType.REVENUE, "4000"),
        _acct("5010", "Cost of goods sold", AccountType.EXPENSE, "5000"),
        _acct("5030", "Delivery expense", AccountType.EXPENSE, "5000"),
    ],
    "services": [
        _acct("4010", "Service revenue", AccountType.REVENUE, "4000"),
        _acct("5010", "Subcontractor cost", AccountType.EXPENSE, "5000"),
    ],
}


def default_chart(activity: str = "services", tenant_id: str = "") -> list[Account]:
    rows = list(_COMMON) + list(_ACTIVITY_EXTRA.get(activity, _ACTIVITY_EXTRA["services"]))
    return [Account(code=c, name=n, type=t, parent_code=p, tenant_id=tenant_id)
            for c, n, t, p in rows]


def validate_chart(accounts: list[Account]) -> list[str]:
    errors = []
    codes = [a.code for a in accounts]
    if len(codes) != len(set(codes)):
        errors.append("Duplicate account codes in chart")
    code_set = set(codes)
    for account in accounts:
        if account.parent_code and account.parent_code not in code_set:
            errors.append(f"Account {account.code} parent {account.parent_code} missing")
    return errors
