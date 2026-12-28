"""Risk classification for actions (drives approval requirements)."""
from __future__ import annotations
from decimal import Decimal
from enum import Enum


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


_EXTERNAL_ACTIONS = {"submit_return", "file_tax", "send_payment", "publish_price",
                     "external_submit", "government_submit", "issue_invoice_final"}
_MONEY_ACTIONS = {"post_journal", "pay", "refund", "close_period", "reopen_period",
                  "approve_return", "issue_credit_note"}
_HIGH_AMOUNT = Decimal("100000")


def classify(action: str, amount=None, external: bool = False) -> RiskLevel:
    action = str(action or "")
    amt = Decimal(str(amount)) if amount not in (None, "") else Decimal("0")
    if action in _EXTERNAL_ACTIONS or external:
        return RiskLevel.CRITICAL if amt >= _HIGH_AMOUNT else RiskLevel.HIGH
    if action in _MONEY_ACTIONS:
        return RiskLevel.HIGH if amt >= _HIGH_AMOUNT else RiskLevel.MEDIUM
    if action.startswith(("delete", "export", "bulk")):
        return RiskLevel.HIGH
    return RiskLevel.LOW


def default_thresholds() -> dict:
    return {"high_amount_sar": str(_HIGH_AMOUNT),
            "note": "Thresholds are policy defaults; tenants override in action_limits."}
