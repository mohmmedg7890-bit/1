"""Stable identifiers."""
from __future__ import annotations
import re
import uuid

_SAFE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def new_id(prefix: str = "") -> str:
    raw = uuid.uuid4().hex
    return f"{prefix}_{raw}" if prefix else raw


def validate_id(value: str, field: str = "id") -> str:
    if not _SAFE.match(str(value or "")):
        raise ValueError(f"Invalid {field}: {value!r}")
    return str(value)
