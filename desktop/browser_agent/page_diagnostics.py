"""Page diagnostics: classify auth walls and page purpose (read-only)."""
from __future__ import annotations
from dataclasses import dataclass, field

try:
    from .dom_reader import PageSnapshot, read_dom
except ImportError:
    from dom_reader import PageSnapshot, read_dom
try:
    from .navigation import NavigationPolicy
except ImportError:
    from navigation import NavigationPolicy


@dataclass
class Diagnosis:
    title: str = ""
    kind: str = "unknown"          # content|login|mfa|captcha|error
    requires_human: list = field(default_factory=list)
    signals: list = field(default_factory=list)
    forms: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"title": self.title, "kind": self.kind,
                "requires_human": self.requires_human, "signals": self.signals,
                "forms": [{"name": f.name, "type": f.input_type, "required": f.required}
                          for f in self.forms]}


def diagnose_snapshot(snapshot: PageSnapshot, text: str = "") -> Diagnosis:
    lowered = (text or "").lower()
    signals = []
    requires_human = []
    kind = "content"
    if snapshot.has_password_field:
        kind = "login"
        signals.append("password field present")
        requires_human.append("credentials entry (MFA/login is human-only)")
    captcha_markers = ("captcha", "recaptcha", "hcaptcha", "turnstile", "i'm not a robot", "أنا لست روبوت", "كابتشا")
    if any(m in lowered for m in captcha_markers):
        kind = "captcha"
        signals.append("CAPTCHA marker detected")
        requires_human.append("CAPTCHA solver — human only, never bypassed")
    mfa_markers = ("verification code", "one-time", "authenticator", "رمز التحقق", "كود التحقق", "nafath", "نفاذ")
    if any(m in lowered for m in mfa_markers):
        if kind == "content":
            kind = "mfa"
        signals.append("MFA/OTP marker detected")
        requires_human.append("MFA/OTP step — human only, never bypassed")
    return Diagnosis(title=snapshot.title, kind=kind, requires_human=requires_human,
                     signals=signals, forms=snapshot.forms)


def diagnose_html(html: str) -> Diagnosis:
    snapshot = read_dom(html)
    return diagnose_snapshot(snapshot, text=html)


def diagnose_url_is_blocked(url: str, policy: NavigationPolicy) -> bool:
    return not policy.allows(url)
