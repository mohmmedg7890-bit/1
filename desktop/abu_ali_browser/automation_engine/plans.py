"""Action plans — immutable descriptions of intent, hashed snapshotted."""
from __future__ import annotations

from dataclasses import dataclass

from ..security.hashing import hash_obj

NAVIGATE = "navigate"
CLICK = "click"
FILL = "fill"
FILL_AND_SUBMIT = "fill_and_submit"
SUBMIT = "submit"
UPLOAD = "upload"
EXTRACT = "extract"
SCREENSHOT = "screenshot"
DIAGNOSE = "diagnose"
WAIT = "wait"

READONLY_KINDS = {NAVIGATE, EXTRACT, SCREENSHOT, DIAGNOSE, WAIT}
STATE_CHANGING_KINDS = {CLICK, FILL, FILL_AND_SUBMIT, SUBMIT, UPLOAD}


@dataclass(frozen=True)
class ActionPlan:
    kind: str
    target_url: str = ""
    selector: str = ""
    text: str = ""
    value: str = ""
    description: str = ""

    @property
    def state_changing(self) -> bool:
        return self.kind in STATE_CHANGING_KINDS

    def snapshot(self) -> dict:
        return {"kind": self.kind, "target_url": self.target_url,
                "selector": self.selector, "text": self.text,
                "value": self.value, "description": self.description}

    def plan_hash(self) -> str:
        return hash_obj(self.snapshot())
