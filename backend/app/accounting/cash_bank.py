"""Cash & bank positions from the ledger (no shadow cash book)."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money
from .general_ledger import balances


def cash_position(entries: list, cash_codes=("1000",), bank_codes=("1100",)) -> dict:
    bals = balances(entries)
    def total(codes):
        return money(sum((bals.get(c, {}).get("balance", ZERO) for c in codes), ZERO))
    cash = total(cash_codes)
    bank = total(bank_codes)
    return {"cash": cash, "bank": bank, "total_liquid": money(cash + bank)}


def bank_fee_entry(tenant_id, entry_date, amount, fee_account="5200", bank_account="1100"):
    """Build (but do not post) a balanced bank-fee journal entry."""
    from .models import JournalEntry, JournalLine
    fee = money(amount)
    if fee <= 0:
        raise ValueError("Bank fee amount must be positive")
    return JournalEntry(tenant_id=tenant_id, entry_date=entry_date, source_type="bank_fee",
                        lines=[JournalLine(account_code=fee_account, debit=fee, description="Bank fee"),
                               JournalLine(account_code=bank_account, credit=fee, description="Bank fee")])
