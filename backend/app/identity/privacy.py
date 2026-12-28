"""Data classification + privacy requests (access / erasure / retention)."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum

from ..core.ids import new_id
from ..core.time import now_utc


class Sensitivity(str, Enum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    SECRET = "secret"


_FIELD_HINTS = [
    (Sensitivity.SECRET, ("password", "secret", "token", "private_key", "otp")),
    (Sensitivity.CONFIDENTIAL, ("vat_number", "iban", "national_id", "passport", "salary", "bank")),
    (Sensitivity.INTERNAL, ("email", "phone", "customer", "guest")),
]


def classify_field(field_name: str) -> Sensitivity:
    lowered = field_name.lower()
    for level, hints in _FIELD_HINTS:
        if any(h in lowered for h in hints):
            return level
    return Sensitivity.INTERNAL


def classify_record(record: dict) -> Sensitivity:
    highest = Sensitivity.PUBLIC
    rank = {s: i for i, s in enumerate(Sensitivity)}
    for key in (record or {}).keys():
        level = classify_field(str(key))
        if rank[level] > rank[highest]:
            highest = level
    return highest


@dataclass
class PrivacyRequest:
    tenant_id: str
    subject_ref: str
    kind: str                      # access | erasure | rectification
    id: str = field(default_factory=lambda: new_id("privacy"))
    status: str = "open"           # open | fulfilled | refused_legal_hold
    created_at: object = field(default_factory=now_utc)
    note: str = ""


def handle_erasure(record: dict, legal_hold: bool = False) -> dict:
    """Financial/legal records are never hard-erased under a hold: they are
    anonymised instead (identifiers replaced, amounts/history retained)."""
    result = dict(record or {})
    if legal_hold:
        for key in list(result):
            if classify_field(str(key)) in (Sensitivity.CONFIDENTIAL, Sensitivity.SECRET):
                result[key] = "***ANONYMISED-LEGAL-HOLD***"
        return {"action": "anonymised", "record": result}
    return {"action": "erase", "record": {}}
