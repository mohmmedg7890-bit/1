"""Phase-1 QR code (TLV encoding) — deterministic and fully local."""
from __future__ import annotations
import base64
from datetime import datetime
from decimal import Decimal

from ...core.money import money


def _tlv(tag: int, value: str) -> bytes:
    raw = str(value).encode("utf-8")
    return bytes([tag, len(raw)]) + raw


def build_qr_tlv(seller_name: str, seller_vat: str, timestamp_iso: str,
                 total_incl_vat, vat_amount) -> str:
    """Tags 1..5 per Phase-1 spec; returns base64 TLV payload."""
    payload = b"".join([
        _tlv(1, seller_name),
        _tlv(2, seller_vat),
        _tlv(3, timestamp_iso),
        _tlv(4, str(money(total_incl_vat))),
        _tlv(5, str(money(vat_amount))),
    ])
    return base64.b64encode(payload).decode("ascii")


def decode_tlv(payload_b64: str) -> dict:
    raw = base64.b64decode(payload_b64)
    fields = {}
    i = 0
    while i + 1 < len(raw):
        tag, length = raw[i], raw[i + 1]
        fields[tag] = raw[i + 2:i + 2 + length].decode("utf-8")
        i += 2 + length
    return fields
