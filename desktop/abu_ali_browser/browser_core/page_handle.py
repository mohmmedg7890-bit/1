"""Page handle: the engine's uniform snapshot of a loaded page."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class PageSnapshotData:
    url: str
    title: str = ""
    html: str = ""
    text: str = ""

    def to_dict(self) -> dict:
        return {"url": self.url, "title": self.title, "html": self.html, "text": self.text}


@dataclass
class PageHandle:
    tab_id: str
    snapshot: PageSnapshotData

    @property
    def url(self) -> str:
        return self.snapshot.url

    @property
    def title(self) -> str:
        return self.snapshot.title

    @property
    def html(self) -> str:
        return self.snapshot.html
