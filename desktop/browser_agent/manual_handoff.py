"""Manual handoff: when the agent hits a human-only wall, it stops cleanly
and preserves evidence + a resume checklist for the operator."""
from __future__ import annotations
from dataclasses import dataclass, field
import time
import uuid


@dataclass
class Handoff:
    reason: str
    url: str = ""
    evidence_refs: list = field(default_factory=list)
    checklist: list = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    status: str = "awaiting_human"


def create_handoff(reason: str, url: str = "", evidence_refs: list | None = None,
                   diagnosis_kind: str = "") -> Handoff:
    checklist = ["Operator completes the human-only step (login/MFA/CAPTCHA) personally",
                 "Verify the page state matches the intended task"]
    if diagnosis_kind in ("login", "mfa", "captcha"):
        checklist.append("Never share credentials/OTP codes with the agent or paste them into chat")
    checklist.append("Resume: re-run diagnostics to confirm the page advanced")
    return Handoff(reason=reason, url=url, evidence_refs=list(evidence_refs or []),
                   checklist=checklist)


def resume_ready(handoff: Handoff, human_confirmed: bool) -> bool:
    handoff.status = "ready_to_resume" if human_confirmed else "awaiting_human"
    return human_confirmed
