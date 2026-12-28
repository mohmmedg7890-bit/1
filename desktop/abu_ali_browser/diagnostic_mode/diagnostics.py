"""Read-only diagnostics pipeline.

Loads a page through an engine (offline or Chromium), analyzes it, and
reports policy verdicts + human requirements. It performs no clicks,
fills, or submissions — by construction it only reads."""
from __future__ import annotations

from dataclasses import dataclass

from ..browser_core.engine import OfflineEngine
from ..page_analyzer.analyzer import Diagnosis, analyze, analyze_html
from ..page_analyzer.dom import read_snapshot
from ..page_analyzer.readability import extract_main_text, word_count
from ..security.hashing import sha256_hex
from ..security.policy import NavigationPolicy


@dataclass
class DiagnosisReport:
    url: str
    diagnosis: Diagnosis
    policy_allows: bool
    html_sha256: str = ""
    main_text_words: int = 0
    forms_count: int = 0
    links_count: int = 0
    mode: str = "diagnostic_mode"

    @property
    def kind(self) -> str:
        return self.diagnosis.kind

    def to_dict(self) -> dict:
        return {"url": self.url, "kind": self.kind,
                "diagnosis": self.diagnosis.to_dict(),
                "policy_allows": self.policy_allows,
                "html_sha256": self.html_sha256,
                "main_text_words": self.main_text_words,
                "forms_count": self.forms_count,
                "links_count": self.links_count,
                "mode": self.mode}


def _report(url: str, html: str, policy: NavigationPolicy | None) -> DiagnosisReport:
    policy = policy or NavigationPolicy()
    snapshot = read_snapshot(html)
    diagnosis = analyze(snapshot, url=url, raw_text=html)
    return DiagnosisReport(
        url=url, diagnosis=diagnosis, policy_allows=policy.allows(url) if url else True,
        html_sha256=sha256_hex((html or "").encode("utf-8")),
        main_text_words=word_count(extract_main_text(html)),
        forms_count=len(snapshot.forms), links_count=len(snapshot.links))


def diagnose_url(engine, url: str, policy: NavigationPolicy | None = None) -> DiagnosisReport:
    snapshot = engine.get(url)
    return _report(snapshot.url or url, snapshot.html, policy)


def diagnose_html(html: str, url: str = "about:offline",
                  policy: NavigationPolicy | None = None) -> DiagnosisReport:
    engine = OfflineEngine()
    engine.register(url, html)
    return diagnose_url(engine, url, policy)


def diagnose_snapshot_html(html: str, url: str = "") -> Diagnosis:
    return analyze_html(html, url=url)
