"""Form field mapping: propose values, never submit credentials."""
from __future__ import annotations
from dataclasses import dataclass

try:
    from .dom_reader import PageSnapshot
except ImportError:
    from dom_reader import PageSnapshot


@dataclass
class FieldMapping:
    field_name: str
    source: str          # where the proposed value comes from (e.g. 'payload.reference')
    sensitive: bool = False


SENSITIVE_NAMES = {"password", "otp", "token", "secret", "cvv", "pin"}


def propose_mappings(snapshot: PageSnapshot, value_sources: dict) -> list[FieldMapping]:
    mappings = []
    for field in snapshot.forms:
        key = (field.name or "").lower()
        sensitive = any(s in key for s in SENSITIVE_NAMES) or field.input_type == "password"
        source = value_sources.get(field.name, "")
        mappings.append(FieldMapping(field_name=field.name, source=source, sensitive=sensitive))
    return mappings


def sensitive_unmapped(mappings: list[FieldMapping]) -> list[str]:
    return [m.field_name for m in mappings if m.sensitive and not m.source]
