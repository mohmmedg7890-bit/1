"""Offline DOM snapshot from HTML text (stdlib parser; no network)."""
from __future__ import annotations

from dataclasses import dataclass, field
from html.parser import HTMLParser


@dataclass
class FormField:
    name: str = ""
    input_type: str = ""
    required: bool = False
    form_action: str = ""
    placeholder: str = ""


@dataclass
class PageSnapshot:
    title: str = ""
    forms: list = field(default_factory=list)        # list[FormField]
    links: list = field(default_factory=list)        # list[str]
    headings: list = field(default_factory=list)     # list[str]
    buttons: list = field(default_factory=list)      # list[str]
    has_password_field: bool = False
    text: str = ""


_SKIP_SUBTREES = {"script", "style"}


class _Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self._in_title = False
        self._skip_depth = 0
        self.forms: list[FormField] = []
        self.links: list[str] = []
        self.headings: list[str] = []
        self.buttons: list[str] = []
        self.has_password = False
        self.text_parts: list[str] = []
        self._current_action = ""
        self._capture: str | None = None
        self._capture_buf: list[str] = []

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if tag in _SKIP_SUBTREES:
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        if tag == "title":
            self._in_title = True
        elif tag == "form":
            self._current_action = attr.get("action", "")
        elif tag == "input":
            field = FormField(name=attr.get("name", ""), input_type=attr.get("type", "text"),
                              required="required" in attr, form_action=self._current_action,
                              placeholder=attr.get("placeholder", ""))
            if field.input_type == "password":
                self.has_password = True
            self.forms.append(field)
        elif tag == "a" and attr.get("href"):
            self.links.append(attr["href"])
        elif tag in ("h1", "h2", "h3"):
            self._capture = "heading"
            self._capture_buf = []
        elif tag == "button":
            self._capture = "button"
            self._capture_buf = []

    def handle_endtag(self, tag):
        if tag in _SKIP_SUBTREES and self._skip_depth:
            self._skip_depth -= 1
            return
        if self._skip_depth:
            return
        if tag == "title":
            self._in_title = False
        elif tag == "form":
            self._current_action = ""
        elif tag in ("h1", "h2", "h3") and self._capture == "heading":
            text = "".join(self._capture_buf).strip()
            if text:
                self.headings.append(text)
            self._capture = None
        elif tag == "button" and self._capture == "button":
            text = "".join(self._capture_buf).strip()
            if text:
                self.buttons.append(text)
            self._capture = None

    def handle_data(self, data):
        if self._skip_depth:
            return
        if self._in_title:
            self.title += data
            return
        if self._capture:
            self._capture_buf.append(data)
        if data.strip():
            self.text_parts.append(data.strip())


def read_snapshot(html: str) -> PageSnapshot:
    parser = _Parser()
    parser.feed(html or "")
    return PageSnapshot(
        title=parser.title.strip(),
        forms=parser.forms,
        links=parser.links,
        headings=parser.headings,
        buttons=parser.buttons,
        has_password_field=parser.has_password,
        text=" ".join(parser.text_parts),
    )
