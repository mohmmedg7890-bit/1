"""Loopback bridge tokens and secret redaction."""
from __future__ import annotations

import hmac
import re
import secrets

_SECRETISH = re.compile(r"(?i)(password|passwd|secret|token|api[_-]?key|otp)\s*[:=]\s*\S+")
_LONG_DIGITS = re.compile(r"\b\d{11,}\b")


def new_token() -> str:
    return secrets.token_urlsafe(32)


def token_valid(provided: str, expected: str) -> bool:
    return bool(provided) and bool(expected) and hmac.compare_digest(str(provided), str(expected))


def mask_secret(value: str) -> str:
    text = str(value or "")
    return "****" + text[-4:] if len(text) > 4 else "****"


def redact_text(text: str) -> str:
    """Mask key=value secrets and long digit runs (VAT/phone-like) in free text."""
    out = _SECRETISH.sub(lambda m: m.group(0).split("=")[0].split(":")[0] + "=****", str(text or ""))
    out = _LONG_DIGITS.sub(lambda m: mask_secret(m.group(0)), out)
    return out


REDACTED = "****"


def redact_obj(value):
    if isinstance(value, dict):
        return {
            k: (
                REDACTED
                if any(s in str(k).lower() for s in ("password", "secret", "token", "otp"))
                else redact_obj(v)
            )
            for k, v in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [redact_obj(v) for v in value]
    if isinstance(value, str):
        return redact_text(value)
    return value


def assert_loopback_host(host: str) -> None:
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise PermissionError("Browser bridge must bind to loopback only")
