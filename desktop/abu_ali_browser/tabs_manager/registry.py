"""Tab registry with a hard cap and single-active semantics."""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field


@dataclass
class Tab:
    session_id: str = ""
    url: str = ""
    title: str = ""
    status: str = "open"      # open|closed
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    created_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return {"id": self.id, "session_id": self.session_id, "url": self.url,
                "title": self.title, "status": self.status, "created_at": self.created_at}


class TabRegistry:
    def __init__(self, max_tabs: int = 50):
        self.max_tabs = max_tabs
        self.tabs: dict[str, Tab] = {}
        self.active_tab_id: str = ""

    def create(self, session_id: str = "", url: str = "", title: str = "") -> Tab:
        open_count = sum(1 for t in self.tabs.values() if t.status == "open")
        if open_count >= self.max_tabs:
            raise RuntimeError(f"Tab limit reached ({self.max_tabs}); close a tab first")
        tab = Tab(session_id=str(session_id), url=str(url), title=str(title))
        self.tabs[tab.id] = tab
        self.active_tab_id = tab.id
        return tab

    def get(self, tab_id: str) -> Tab:
        tab = self.tabs.get(str(tab_id))
        if tab is None:
            raise LookupError(f"Tab not found: {tab_id}")
        return tab

    def close(self, tab_id: str) -> Tab:
        tab = self.get(tab_id)
        tab.status = "closed"
        if self.active_tab_id == tab.id:
            remaining = [t for t in self.tabs.values() if t.status == "open"]
            self.active_tab_id = remaining[-1].id if remaining else ""
        return tab

    def activate(self, tab_id: str) -> Tab:
        tab = self.get(tab_id)
        if tab.status != "open":
            raise RuntimeError(f"Cannot activate closed tab: {tab_id}")
        self.active_tab_id = tab.id
        return tab

    def update(self, tab_id: str, **fields) -> Tab:
        tab = self.get(tab_id)
        for key, value in fields.items():
            if hasattr(tab, key):
                setattr(tab, key, value)
        return tab

    def list(self, session_id: str | None = None, include_closed: bool = False) -> list[Tab]:
        return [t for t in self.tabs.values()
                if (include_closed or t.status == "open")
                and (session_id is None or t.session_id == str(session_id))]
