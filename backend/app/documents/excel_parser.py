"""Spreadsheet parser (CSV always; XLSX via optional openpyxl)."""
from __future__ import annotations
import csv
import io


def parse_csv(data: bytes) -> list[dict]:
    text = data.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    return [dict(row) for row in reader]


def parse_xlsx(data: bytes) -> list[dict]:
    try:
        import openpyxl  # optional dependency
    except ImportError:
        raise RuntimeError("openpyxl is not installed; CSV import is supported natively")
    wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [str(h) if h is not None else f"col{i}" for i, h in enumerate(rows[0])]
    return [{headers[i]: row[i] for i in range(len(headers)) if i < len(row)} for row in rows[1:]]
