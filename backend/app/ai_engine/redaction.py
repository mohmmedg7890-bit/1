"""Redaction of secrets/personal data before any model call or log."""
from __future__ import annotations
import re

_PATTERNS = [
    # Saudi VAT number (15 digits starting/ending with 3) — partially masked
    (re.compile(r"\b3\d{13}3\b"), lambda m: m.group(0)[:3] + "*********" + m.group(0)[-3:]),
    (re.compile(r"\b(?:\+?966|0)5\d{8}\b"), "***PHONE***"),
    (re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "***EMAIL***"),
    (re.compile(r"\b(?:\d[ -]?){13,18}\d\b"), "***CARD***"),
    (re.compile(r"(?i)(password|secret|token|api[_-]?key)\s*[:=]\s*\S+"), r"\1=***"),
    (re.compile(r"\bSA\d{2}\s?[A-Z0-9 ]{20,}\b"), "***IBAN***"),
]


def redact_text(text: str) -> str:
    out = str(text or "")
    for pattern, repl in _PATTERNS:
        out = pattern.sub(repl, out)
    return out


def redact_obj(value):
    if isinstance(value, dict):
        return {k: redact_obj(v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_obj(v) for v in value]
    if isinstance(value, str):
        return redact_text(value)
    return value


def contains_sensitive(text: str) -> bool:
    return redact_text(text) != str(text or "")
