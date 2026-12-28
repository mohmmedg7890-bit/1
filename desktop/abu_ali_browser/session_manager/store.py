"""Named sessions: profile dirs + tab memberships, JSON persistence.

Session state persisted here is metadata only (names, tab ids, profile
paths) — never cookies or credentials."""
from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass, field

from ..browser_core.profiles import ProfileManager


@dataclass
class BrowserSession:
    name: str
    profile_dir: str = ""
    status: str = "active"       # active|closed
    tab_ids: list = field(default_factory=list)
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    created_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name, "profile_dir": self.profile_dir,
                "status": self.status, "tab_ids": list(self.tab_ids),
                "created_at": self.created_at}


class SessionStore:
    def __init__(self, root: str | None = None, profiles: ProfileManager | None = None):
        self.profiles = profiles or ProfileManager(root)
        self.path = self.profiles.root / "sessions.json"
        self.sessions: dict[str, BrowserSession] = {}
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                for row in data.get("sessions", []):
                    session = BrowserSession(**{k: row[k] for k in
                                                ("name", "profile_dir", "status", "tab_ids", "id", "created_at")
                                                if k in row})
                    self.sessions[session.id] = session
            except Exception:
                self.sessions = {}

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".json.tmp")
        payload = {"sessions": [s.to_dict() for s in self.sessions.values()]}
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)

    def create(self, name: str) -> BrowserSession:
        profile = self.profiles.ensure(name)
        session = BrowserSession(name=str(name), profile_dir=str(profile))
        self.sessions[session.id] = session
        self.save()
        return session

    def get(self, session_id: str) -> BrowserSession:
        session = self.sessions.get(str(session_id))
        if session is None:
            raise LookupError(f"Session not found: {session_id}")
        return session

    def list(self) -> list[BrowserSession]:
        return list(self.sessions.values())

    def attach_tab(self, session_id: str, tab_id: str) -> BrowserSession:
        session = self.get(session_id)
        if session.status != "active":
            raise RuntimeError(f"Session is closed: {session_id}")
        if str(tab_id) not in session.tab_ids:
            session.tab_ids.append(str(tab_id))
        self.save()
        return session

    def close(self, session_id: str) -> BrowserSession:
        session = self.get(session_id)
        session.status = "closed"
        self.save()
        return session
