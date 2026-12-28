"""Page classification: content | login | mfa | captcha | error | empty.

The analyzer only *detects* human-only walls; it never tries to pass them."""
from __future__ import annotations

from dataclasses import dataclass, field

from .dom import PageSnapshot, read_snapshot

_CAPTCHA_MARKERS = ("captcha", "recaptcha", "hcaptcha", "turnstile", "i'm not a robot",
                    "أنا لست روبوت", "كابتشا", "التحقق البشري")
_MFA_MARKERS = ("verification code", "one-time passcode", "authenticator app",
                "رمز التحقق", "كود التحقق", "nafath", "نفاذ")
_ERROR_MARKERS = ("page not found", "404", "internal server error", "500",
                  "الصفحة غير موجودة", "حدث خطأ")
_SENSITIVE_HINTS = ("password", "otp", "token", "secret", "cvv", "pin", "ssn", "national")


@dataclass
class Diagnosis:
    kind: str = "unknown"
    title: str = ""
    url: str = ""
    signals: list = field(default_factory=list)
    requires_human: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"kind": self.kind, "title": self.title, "url": self.url,
                "signals": list(self.signals), "requires_human": list(self.requires_human)}


HUMAN_ONLY_KINDS = {"login", "mfa", "captcha"}


def sensitive_fields(snapshot: PageSnapshot) -> list[str]:
    names = []
    for form_field in snapshot.forms:
        key = (form_field.name or "").lower()
        if form_field.input_type == "password" or any(s in key for s in _SENSITIVE_HINTS):
            names.append(form_field.name or form_field.input_type)
    return names


def analyze(snapshot: PageSnapshot, url: str = "", raw_text: str = "") -> Diagnosis:
    haystack = f"{snapshot.title} {raw_text or snapshot.text}".lower()
    signals: list[str] = []
    requires_human: list[str] = []
    kind = "content"

    if not snapshot.text.strip() and not snapshot.forms:
        return Diagnosis(kind="empty", title=snapshot.title, url=url,
                         signals=["no visible text or forms"],
                         requires_human=["page appears blank; verify manually"])
    if any(m in haystack for m in _CAPTCHA_MARKERS):
        kind = "captcha"
        signals.append("CAPTCHA marker detected")
        requires_human.append("CAPTCHA step is human-only (never bypassed)")
    if any(m in haystack for m in _MFA_MARKERS):
        if kind == "content":
            kind = "mfa"
        signals.append("MFA/OTP marker detected")
        requires_human.append("MFA/OTP step is human-only (never bypassed)")
    if snapshot.has_password_field:
        if kind == "content":
            kind = "login"
        signals.append("password field present")
        requires_human.append("credentials entry is human-only")
    if kind == "content" and any(m in haystack for m in _ERROR_MARKERS):
        # weak markers like bare 404 only count with error-ish context
        if "page not found" in haystack or "الصفحة غير موجودة" in haystack or "internal server error" in haystack:
            kind = "error"
            signals.append("error page markers")
    return Diagnosis(kind=kind, title=snapshot.title, url=url,
                     signals=signals, requires_human=requires_human)


def analyze_html(html: str, url: str = "") -> Diagnosis:
    snapshot = read_snapshot(html)
    return analyze(snapshot, url=url, raw_text=html)
