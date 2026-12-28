"""Event contracts sent to the Abu Ali platform."""
from __future__ import annotations

import time

SCHEMA_VERSION = 1


def build_event(kind: str, payload: dict, source: str = "abu_ali_browser") -> dict:
    return {"schema": SCHEMA_VERSION, "kind": str(kind), "source": source,
            "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "payload": dict(payload or {})}
