"""Corrections by reversal: the original posted entry is never edited."""
from __future__ import annotations

from ..core.errors import InvalidTransitionError
from .models import JournalEntry, JournalLine


def create_reversal(original: JournalEntry, entry_date, reason: str = "", actor: str = "") -> JournalEntry:
    if original.status not in ("posted",):
        raise InvalidTransitionError("Only a posted entry can be reversed")
    if original.reversed_by_entry_id:
        raise InvalidTransitionError("Entry has already been reversed")
    lines = [JournalLine(account_code=l.account_code, debit=l.credit, credit=l.debit,
                         description=f"Reversal: {l.description}".strip(),
                         cost_center=l.cost_center, counterparty=l.counterparty)
             for l in original.lines]
    reversal = JournalEntry(
        tenant_id=original.tenant_id, entry_date=entry_date, lines=lines,
        description=f"Reversal of {original.id}: {reason}".strip(),
        source_type="adjustment", source_key=f"reversal:{original.id}",
        source_ref=original.id, reverses_entry_id=original.id)
    original.reversed_by_entry_id = reversal.id
    original.status = "reversed"
    _ = actor
    return reversal
