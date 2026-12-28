"""CSV export (UTF-8 BOM for Excel Arabic; injection-safe cell prefixes)."""
from __future__ import annotations
import csv
import io


def _safe(value):
    text = "" if value is None else str(value)
    if text[:1] in ("=", "+", "-", "@", "\t", "\r"):
        text = "'" + text
    return text


def to_csv(rows: list[dict], fieldnames: list[str] | None = None) -> bytes:
    names = fieldnames or (list(rows[0].keys()) if rows else [])
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=names, extrasaction="ignore")
    writer.writeheader()
    for row in rows or []:
        writer.writerow({k: _safe(row.get(k, "")) for k in names})
    return ("\ufeff" + buffer.getvalue()).encode("utf-8")
