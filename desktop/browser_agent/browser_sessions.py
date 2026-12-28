"""Local browser session registry (single operator machine)."""
from __future__ import annotations
import time
from dataclasses import dataclass, field
import uuid


@dataclass
class BrowserSession:
    label: str = "default"
    current_url: str = ""
    started_at: float = field(default_factory=time.time)
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])


class SessionRegistry:
    def __init__(self):
        self.sessions: dict[str, BrowserSession] = {}

    def create(self, label: str = "default") -> BrowserSession:
        session = BrowserSession(label=label)
        self.sessions[session.id] = session
        return session

    def get(self, session_id: str) -> BrowserSession:
        session = self.sessions.get(session_id)
        if session is None:
            raise KeyError(f"Browser session not found: {session_id}")
        return session

    def set_url(self, session_id: str, url: str) -> BrowserSession:
        session = self.get(session_id)
        session.current_url = url
        return session

    def close(self, session_id: str) -> None:
        self.sessions.pop(session_id, None)
