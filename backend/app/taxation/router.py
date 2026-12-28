"""Taxation route handlers wrapping the core engine + lifecycle."""
from __future__ import annotations
from datetime import date as _date

from ..core.money import money


def _calculate(ctx, payload):
    from abu_ali_tax.ingest import load_invoices_json
    import json as _json
    from pathlib import Path as _Path
    invoices = []
    for path in payload.get("invoice_files", []):
        invoices += load_invoices_json(_Path(path))
    from .vat_engine import calculate_extended
    start = _date.fromisoformat(str(payload.get("period_start")))
    end = _date.fromisoformat(str(payload.get("period_end")))
    extended = calculate_extended(invoices, start, end,
                                  reverse_charge_items=payload.get("reverse_charge_items", []),
                                  partial_exemption=payload.get("partial_exemption"))
    data = extended.to_dict()
    for key in ("output_vat", "deductible_input_vat", "net_vat_due", "net_vat_due_extended"):
        if key in data:
            data[key] = str(money(data[key])) if data[key] is not None else None
    return {"ok": not extended.core.errors, **data}


def _calendar(ctx, payload):
    from .tax_calendar import generate_calendar
    year = int(payload.get("year", 2026))
    entries = generate_calendar(year, str(payload.get("frequency", "monthly")))
    return {"ok": True, "entries": [
        {"period_start": str(e.period_start), "period_end": str(e.period_end),
         "filing_due_date": str(e.filing_due_date)} for e in entries]}


HANDLERS = {"calculate": _calculate, "calendar": _calendar}
