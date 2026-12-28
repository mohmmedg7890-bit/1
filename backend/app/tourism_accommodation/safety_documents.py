"""Safety documents checklist with expiry tracking."""
from __future__ import annotations
from datetime import date


def safety_status(documents: list[dict], as_of=None, warn_days: int = 60) -> list[dict]:
    as_of = date.fromisoformat(as_of) if isinstance(as_of, str) else as_of
    out = []
    for doc in documents or []:
        expiry = doc.get("expiry_date")
        if isinstance(expiry, str):
            expiry = date.fromisoformat(expiry)
        if expiry is None:
            status = "unknown_expiry"
        elif as_of and expiry < as_of:
            status = "expired"
        elif as_of and (expiry - as_of).days <= warn_days:
            status = "expiring_soon"
        else:
            status = "valid"
        out.append({"name": doc.get("name"), "status": status,
                    "expiry_date": str(expiry) if expiry else None})
    return out
