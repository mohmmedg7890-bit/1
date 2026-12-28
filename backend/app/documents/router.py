"""Documents route handlers."""
from __future__ import annotations

from .classification import classify
from .field_extraction import extract_invoice_fields
from .upload_validation import validate_upload


def _validate(ctx, payload):
    data = bytes.fromhex(str(payload.get("data_hex", ""))) if payload.get("data_hex") else b""
    errors = validate_upload(str(payload.get("filename", "")), data)
    return {"ok": not errors, "errors": errors}


def _classify(ctx, payload):
    return {"ok": True, "classification": classify(str(payload.get("filename", "")),
                                                    str(payload.get("text", "")))}


def _extract(ctx, payload):
    fields = extract_invoice_fields(str(payload.get("text", "")))
    return {"ok": True, "fields": [{"name": f.name, "value": f.value, "confidence": f.confidence}
                                   for f in fields]}


HANDLERS = {"validate_upload": _validate, "classify": _classify, "extract": _extract}
