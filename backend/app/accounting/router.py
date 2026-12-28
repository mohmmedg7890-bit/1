"""Accounting route handlers (framework-agnostic, dict in/out)."""
from __future__ import annotations

from ..core.money import money
from .general_ledger import balances as _balances
from .models import JournalEntry, JournalLine
from .posting import PostingService
from .receivables import aging as _aging
from .trial_balance import build_trial_balance

_service = PostingService()


def _post_entry(ctx, payload):
    lines = [JournalLine(account_code=str(l.get("account_code", "")),
                         debit=money(l.get("debit", 0)), credit=money(l.get("credit", 0)),
                         description=str(l.get("description", "")))
             for l in payload.get("lines", [])]
    entry = JournalEntry(tenant_id=str(payload.get("tenant_id") or getattr(ctx, "tenant_id", "")),
                         entry_date=payload.get("entry_date", ""),
                         lines=lines, description=str(payload.get("description", "")),
                         source_type=str(payload.get("source_type", "manual")),
                         source_key=str(payload.get("source_key", "")))
    posted = _service.post_new(entry)
    return {"ok": True, "entry_id": posted.id, "status": posted.status,
            "total_debit": str(posted.total_debit)}


def _trial_balance(ctx, payload):
    entries = _service.posted_entries(str(payload.get("tenant_id", "")))
    tb = build_trial_balance(entries)
    tb["total_debit"] = str(tb["total_debit"]); tb["total_credit"] = str(tb["total_credit"])
    return {"ok": True, **tb}


def _receivables_aging(ctx, payload):
    from datetime import date as _date
    as_of = _date.fromisoformat(str(payload.get("as_of"))) if payload.get("as_of") else _date.today()
    result = _aging(payload.get("invoices", []), as_of)
    result["buckets"] = {k: str(v) for k, v in result["buckets"].items()}
    result["total_open"] = str(result["total_open"])
    return {"ok": True, **result}


HANDLERS = {"post_entry": _post_entry, "trial_balance": _trial_balance,
            "receivables_aging": _receivables_aging}
