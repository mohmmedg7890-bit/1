"""Offset pagination + sorting contracts."""
from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class PageRequest:
    page: int = 1
    page_size: int = 25
    sort_by: str = "created_at"
    descending: bool = False

    def __post_init__(self):
        if self.page < 1:
            raise ValueError("page must be >= 1")
        if not (1 <= self.page_size <= 200):
            raise ValueError("page_size must be between 1 and 200")


@dataclass
class Page:
    items: list
    total: int
    page: int
    page_size: int

    @property
    def pages(self) -> int:
        return max(1, -(-self.total // max(1, self.page_size)))

    def to_dict(self, serialize=lambda x: x) -> dict:
        return {"items": [serialize(i) for i in self.items], "total": self.total,
                "page": self.page, "page_size": self.page_size, "pages": self.pages}


def paginate(seq, request: PageRequest, key=None) -> Page:
    items = list(seq)
    if key is not None:
        items.sort(key=key, reverse=request.descending)
    total = len(items)
    start = (request.page - 1) * request.page_size
    return Page(items[start:start + request.page_size], total, request.page, request.page_size)


def parse_page_query(query: dict) -> PageRequest:
    return PageRequest(
        page=int(query.get("page", 1)), page_size=int(query.get("page_size", 25)),
        sort_by=str(query.get("sort_by", "created_at")),
        descending=str(query.get("desc", "")).lower() in ("1", "true", "yes"))
