"""Excel export via optional openpyxl."""
from __future__ import annotations
import io


def to_xlsx(rows: list[dict], sheet: str = "Sheet1") -> bytes:
    try:
        import openpyxl
    except ImportError:
        raise RuntimeError("openpyxl is not installed; use CSV export")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet[:31]
    if rows:
        headers = list(rows[0].keys())
        ws.append(headers)
        for row in rows:
            ws.append([row.get(h) for h in headers])
    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
