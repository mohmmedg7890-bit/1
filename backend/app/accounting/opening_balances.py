"""Opening balances import: must balance before it can post."""
from __future__ import annotations
from decimal import Decimal

from ..core.errors import ValidationAppError
from ..core.money import ZERO, money
from .models import JournalEntry, JournalLine


def build_opening_entry(tenant_id, entry_date, balances: dict[str, Decimal]) -> JournalEntry:
    """balances: account_code -> signed amount (positive = debit balance,
    negative = credit balance). Debits must equal credits."""
    lines = []
    for code in sorted(balances or {}):
        amount = money(balances[code])
        if amount > 0:
            lines.append(JournalLine(account_code=code, debit=amount, description="Opening balance"))
        elif amount < 0:
            lines.append(JournalLine(account_code=code, credit=money(-amount), description="Opening balance"))
    entry = JournalEntry(tenant_id=tenant_id, entry_date=entry_date, lines=lines,
                         description="Opening balances", source_type="opening",
                         source_key="opening_balances")
    if not entry.is_balanced():
        raise ValidationAppError(
            f"Opening balances do not balance: {entry.total_debit} != {entry.total_credit}",
            "الأرصدة الافتتاحية غير متوازنة")
    return entry
