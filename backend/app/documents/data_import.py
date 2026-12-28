"""Bulk data import with per-row validation and idempotency keys."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.ids import new_id


@dataclass
class ImportResult:
    batch_id: str
    accepted: list = field(default_factory=list)
    rejected: list = field(default_factory=list)   # {row, reason}
    duplicates: int = 0


def import_rows(rows: list[dict], validator, seen_keys: set | None = None,
                key_field: str = "id") -> ImportResult:
    seen = seen_keys if seen_keys is not None else set()
    result = ImportResult(batch_id=new_id("batch"))
    for index, row in enumerate(rows or []):
        key = str(row.get(key_field, "")) if key_field else ""
        if key and key in seen:
            result.duplicates += 1
            continue
        errors = validator(row)
        if errors:
            result.rejected.append({"row": index, "reason": "; ".join(map(str, errors)), "data": row})
            continue
        result.accepted.append(row)
        if key:
            seen.add(key)
    return result
