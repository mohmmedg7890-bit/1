"""Labour-compliance checklist — items need dated official sources."""
from __future__ import annotations


def checklist(items: list[dict]) -> dict:
    """items: {name, source_ref, verified}. Unverified items are flagged,
    never presented as compliant."""
    unverified = [i.get("name") for i in items or []
                 if not i.get("source_ref") or not i.get("verified")]
    return {"total": len(items or []), "unverified": unverified,
            "all_verified": not unverified,
            "note": "Verify each item against its dated official source before relying on it."}
