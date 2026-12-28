"""Structured extraction results — every output carries provenance."""
from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass
class ExtractionResult:
    data: object
    source_url: str = ""
    method: str = ""
    extracted_at: float = field(default_factory=time.time)
    provenance: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"data": self.data, "source_url": self.source_url, "method": self.method,
                "extracted_at": self.extracted_at, "provenance": self.provenance}


def tables_to_records(table: list[list[str]], first_row_headers: bool = True) -> list[dict]:
    if not table:
        return []
    rows = table
    if first_row_headers and len(table) > 1:
        headers = [h or f"col{i}" for i, h in enumerate(table[0])]
        records = []
        for row in table[1:]:
            records.append({headers[i]: (row[i] if i < len(row) else "")
                            for i in range(len(headers))})
        return records
    return [{"col%d" % i: cell for i, cell in enumerate(row)} for row in rows]


def wrap(data, source_url: str, method: str, **extra) -> ExtractionResult:
    return ExtractionResult(data=data, source_url=source_url, method=method,
                            provenance={"engine": "abu_ali_browser.data_extraction", **extra})
