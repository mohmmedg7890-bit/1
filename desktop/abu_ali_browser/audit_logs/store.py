"""Append-only audit log with SHA-256 hash chaining.

Each entry hashes (prev_hash + canonical entry). Tampering with any
historical line breaks verification from that entry onward. Secrets
are redacted before storage."""
from __future__ import annotations

import json
import time
from pathlib import Path

from ..security.hashing import hash_obj
from ..security.tokens import redact_obj

GENESIS = "GENESIS"


class AuditLog:
    def __init__(self, path: str | None = None):
        self.path = Path(path) if path else None
        self.entries: list[dict] = []
        if self.path and self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    self.entries.append(json.loads(line))

    def _last_hash(self) -> str:
        return self.entries[-1]["entry_hash"] if self.entries else GENESIS

    def record(self, actor: str, action: str, entity: str = "", details: dict | None = None) -> dict:
        entry = {
            "seq": len(self.entries) + 1,
            "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "actor": str(actor),
            "action": str(action),
            "entity": str(entity),
            "details": redact_obj(details or {}),
            "prev_hash": self._last_hash(),
        }
        entry["entry_hash"] = hash_obj(entry)
        self.entries.append(entry)
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False, sort_keys=False) + "\n")
        return entry

    def verify_chain(self) -> tuple[bool, int | None]:
        prev = GENESIS
        for entry in self.entries:
            if entry.get("prev_hash") != prev:
                return False, entry.get("seq")
            body = {k: v for k, v in entry.items() if k != "entry_hash"}
            if hash_obj(body) != entry.get("entry_hash"):
                return False, entry.get("seq")
            prev = entry["entry_hash"]
        return True, None

    def query(self, action: str | None = None, limit: int = 100) -> list[dict]:
        rows = [e for e in self.entries if action is None or e["action"] == action]
        return rows[-limit:]
