"""Versioning: effective-dated documents; superseded ones stay retrievable."""
from __future__ import annotations


def _active(doc, as_of) -> bool:
    frm = doc.effective_from
    to = doc.effective_to
    if frm is not None and str(as_of) < str(frm):
        return False
    if to is not None and str(as_of) > str(to):
        return False
    return True


def active_documents(documents: list, as_of) -> list:
    return [d for d in documents or [] if _active(d, as_of)]


def superseded_by(documents: list, doc_id: str) -> list:
    return [d for d in documents or [] if d.supersedes == doc_id]
