"""Reporting route handlers."""
from __future__ import annotations

from .evidence_manifest import build_manifest
from .executive_reports import executive_summary


def _exec_summary(ctx, payload):
    result = executive_summary(str(payload.get("period", "")), payload.get("figures", {}))
    return {"ok": True, **result}


def _manifest(ctx, payload):
    manifest = build_manifest(str(payload.get("report_kind", "")), payload.get("sources", []))
    return {"ok": True, "manifest_id": manifest.id, "fingerprint": manifest.fingerprint,
            "entries": len(manifest.entries)}


HANDLERS = {"executive_summary": _exec_summary, "manifest": _manifest}
