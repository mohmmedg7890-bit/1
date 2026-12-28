"""Hashing helpers (SHA-256 over bytes / canonical JSON)."""
from __future__ import annotations

import hashlib
import json


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")


def hash_obj(obj) -> str:
    return sha256_hex(canonical_json(obj))
