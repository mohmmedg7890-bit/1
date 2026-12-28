"""Approval snapshots: an approval binds to an immutable data hash.
Any later change invalidates the approval automatically (spec rule 7)."""
from __future__ import annotations
import hashlib
import json


def snapshot_hash(payload) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def verify_snapshot(payload, expected_hash: str) -> bool:
    return bool(expected_hash) and snapshot_hash(payload) == expected_hash


def assert_snapshot_unchanged(payload, expected_hash: str) -> None:
    from ..core.errors import ConflictError
    if not verify_snapshot(payload, expected_hash):
        raise ConflictError(
            "Data changed since approval; the approval is invalidated and must be re-issued",
            "تغيرت البيانات منذ الاعتماد؛ الاعتماد لاغٍ ويجب إصداره من جديد")
