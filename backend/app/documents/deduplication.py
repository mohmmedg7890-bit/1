"""Deduplication by content hash + business keys."""
from __future__ import annotations


def business_key(invoice_no: str, date_value, amount) -> str:
    return f"{str(invoice_no).strip().lower()}|{date_value}|{amount}"


def partition(rows: list[dict], key_fn) -> dict:
    seen: set = set()
    unique, duplicates = [], []
    for row in rows or []:
        key = key_fn(row)
        if key in seen:
            duplicates.append(row)
        else:
            seen.add(key)
            unique.append(row)
    return {"unique": unique, "duplicates": duplicates}
