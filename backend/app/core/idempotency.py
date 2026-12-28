"""Idempotency keys: same key + same payload = same result; different
payload under the same key = conflict (never a silent double-execution)."""
from __future__ import annotations
import hashlib
import json
from dataclasses import dataclass

from .errors import ConflictError
from .time import now_utc


def payload_hash(payload) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@dataclass
class IdempotencyRecord:
    key: str
    tenant_id: str
    payload_hash: str
    result: object = None
    created_at: object = None


class IdempotencyStore:
    def __init__(self):
        self._records: dict[tuple[str, str], IdempotencyRecord] = {}

    def execute_once(self, tenant_id: str, key: str, payload, fn):
        if not key:
            raise ValueError("Idempotency key is required for this operation")
        digest = payload_hash(payload)
        existing = self._records.get((str(tenant_id), key))
        if existing is not None:
            if existing.payload_hash != digest:
                raise ConflictError(
                    "Idempotency key reused with a different payload",
                    "تمت إعادة استخدام مفتاح عدم التكرار بحمولة مختلفة")
            return existing.result
        result = fn()
        self._records[(str(tenant_id), key)] = IdempotencyRecord(
            key=key, tenant_id=str(tenant_id), payload_hash=digest,
            result=result, created_at=now_utc())
        return result

    def get(self, tenant_id: str, key: str) -> IdempotencyRecord | None:
        return self._records.get((str(tenant_id), key))
