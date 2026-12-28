"""Submission receipt verification for portal filings."""
from __future__ import annotations


def verify_receipt(packet: dict) -> dict:
    """A filing is only 'filed' when a receipt reference exists."""
    receipt = str((packet or {}).get("receipt_ref", "") or "").strip()
    status = (packet or {}).get("status", "")
    return {"filed": bool(receipt),
            "status": status if receipt else "not_filed",
            "receipt_ref": receipt,
            "note": "No receipt reference = not filed, regardless of internal workflow state."}
