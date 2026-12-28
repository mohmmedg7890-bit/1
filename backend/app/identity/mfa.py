"""TOTP multi-factor authentication (RFC 6238, stdlib only)."""
from __future__ import annotations
import base64
import hashlib
import hmac
import secrets
import struct
import time


def generate_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")


def _hotp(secret_b32: str, counter: int, digits: int = 6) -> str:
    key = base64.b32decode(secret_b32 + "=" * (-len(secret_b32) % 8))
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code = (struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF) % (10 ** digits)
    return str(code).zfill(digits)


def totp_now(secret_b32: str, at: float | None = None, digits: int = 6) -> str:
    counter = int((at if at is not None else time.time()) // 30)
    return _hotp(secret_b32, counter, digits)


def verify_totp(secret_b32: str, code: str, at: float | None = None, window: int = 1) -> bool:
    if not secret_b32 or not code:
        return False
    counter = int((at if at is not None else time.time()) // 30)
    for delta in range(-window, window + 1):
        if hmac.compare_digest(_hotp(secret_b32, counter + delta), str(code).strip()):
            return True
    return False


def provisioning_uri(secret_b32: str, account: str, issuer: str = "Abu Ali AI") -> str:
    return (f"otpauth://totp/{issuer}:{account}"
            f"?secret={secret_b32}&issuer={issuer}&algorithm=SHA1&digits=6&period=30")


def generate_backup_codes(count: int = 8) -> list[str]:
    return [secrets.token_hex(4).upper() for _ in range(count)]


def hash_backup_code(code: str) -> str:
    return hashlib.sha256(code.strip().upper().encode()).hexdigest()
