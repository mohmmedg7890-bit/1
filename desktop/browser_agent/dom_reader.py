"""Offline DOM reading from HTML text (stdlib parser; no network)."""
from __future__ import annotations
from dataclasses import dataclass, field
from html.parser import HTMLParser


@dataclass
class FormField:
    name: str = ""
    input_type: str = ""
    required: bool = False
    form_action: str = ""


@dataclass
class PageSnapshot:
    title: str = ""
    forms: list = field(default_factory=list)      # list[FormField]
    links: list = field(default_factory=list)      # list[str] hrefs
    has_password_field: bool = False
    text_length: int = 0


class _Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self._in_title = False
        self.forms: list[FormField] = []
        self.links: list[str] = []
        self.has_password = False
        self.text_parts: list[str] = []
        self._current_action = ""

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if tag == "title":
            self._in_title = True
        elif tag == "form":
            self._current_action = attr.get("action", "")
        elif tag == "input":
            field = FormField(name=attr.get("name", ""), input_type=attr.get("type", "text"),
                              required="required" in attr, form_action=self._current_action)
            if field.input_type == "password":
                self.has_password = True
            self.forms.append(field)
        elif tag == "a" and attr.get("href"):
            self.links.append(attr["href"])

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag == "form":
            self._current_action = ""

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if data.strip():
            self.text_parts.append(data)


def read_dom(html: str) -> PageSnapshot:
    parser = _Parser()
    parser.feed(html or "")
    return PageSnapshot(title=parser.title.strip(), forms=parser.forms,
                        links=parser.links, has_password_field=parser.has_password,
                        text_length=sum(len(t) for t in parser.text_parts))
