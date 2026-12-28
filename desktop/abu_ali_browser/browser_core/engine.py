"""Chromium engine boundary.

- OfflineEngine: deterministic, works on registered/saved HTML (tests,
  diagnostics). Always available.
- PlaywrightEngine: live Chromium via Playwright when installed; raises
  BrowserUnavailableError with guidance otherwise — never pretends to
  have browsed when it has not.
"""
from __future__ import annotations

import os
import shutil

from .page_handle import PageHandle, PageSnapshotData
from .profiles import ProfileManager

_CHROMIUM_CANDIDATES = ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "chrome")


class BrowserUnavailableError(RuntimeError):
    pass


def detect_chromium() -> str | None:
    env = os.environ.get("ABU_ALI_CHROMIUM_PATH", "")
    if env and os.path.exists(env):
        return env
    for name in _CHROMIUM_CANDIDATES:
        found = shutil.which(name)
        if found:
            return found
    return None


def playwright_available() -> bool:
    try:
        import playwright  # noqa: F401
        return True
    except ImportError:
        return False


def build_launch_args(profile_dir: str, headless: bool = False) -> list[str]:
    """Pure function: Chromium flags for a persistent-profile launch."""
    args = [
        f"--user-data-dir={profile_dir}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-blink-features=AutomationControlled",
    ]
    if headless:
        args.append("--headless=new")
    return args


class OfflineEngine:
    """Serves registered pages by URL; used for diagnostics and tests."""

    name = "offline"

    def __init__(self):
        self._pages: dict[str, PageSnapshotData] = {}

    def register(self, url: str, html: str, title: str = "", text: str = "") -> PageSnapshotData:
        snapshot = PageSnapshotData(url=url, title=title, html=html, text=text)
        self._pages[url] = snapshot
        return snapshot

    def get(self, url: str) -> PageSnapshotData:
        snapshot = self._pages.get(str(url))
        if snapshot is None:
            raise LookupError(f"OfflineEngine has no page registered for: {url}")
        return snapshot

    def open_tab(self, tab_id: str, url: str) -> PageHandle:
        return PageHandle(tab_id=tab_id, snapshot=self.get(url))

    def screenshot_bytes(self, url: str) -> bytes:
        raise BrowserUnavailableError("OfflineEngine cannot capture screenshots; use PlaywrightEngine")


class PlaywrightEngine:
    """Live Chromium through Playwright (optional dependency)."""

    name = "playwright-chromium"

    def __init__(self, headless: bool = False, profile_name: str = "default",
                 profiles: ProfileManager | None = None):
        self.headless = headless
        self.profiles = profiles or ProfileManager()
        self.profile_dir = str(self.profiles.ensure(profile_name))
        self._browser = None
        self._context = None
        self._playwright = None

    def _require(self) -> None:
        if not playwright_available():
            raise BrowserUnavailableError(
                "Playwright is not installed. Install the chromium extra: "
                "pip install 'abu-ali-browser[chromium]' && playwright install chromium")
        if detect_chromium() is None and not os.environ.get("ABU_ALI_CHROMIUM_PATH"):
            raise BrowserUnavailableError(
                "No Chromium executable found on PATH. Install Chromium or set ABU_ALI_CHROMIUM_PATH")

    def start(self):
        self._require()
        from playwright.sync_api import sync_playwright

        self._playwright = sync_playwright().start()
        executable = detect_chromium()
        launch_args = [a for a in build_launch_args(self.profile_dir, self.headless)
                       if not a.startswith("--headless")]
        self._context = self._playwright.chromium.launch_persistent_context(
            user_data_dir=self.profile_dir,
            headless=self.headless,
            executable_path=executable or None,
            args=launch_args,
        )
        return self

    def get(self, url: str) -> PageSnapshotData:
        if self._context is None:
            self.start()
        page = self._context.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60_000)
        html = page.content()
        title = page.title()
        try:
            text = page.inner_text("body")
        except Exception:
            text = ""
        return PageSnapshotData(url=page.url, title=title, html=html, text=text)

    def open_tab(self, tab_id: str, url: str) -> PageHandle:
        return PageHandle(tab_id=tab_id, snapshot=self.get(url))

    def screenshot_bytes(self, url: str) -> bytes:
        if self._context is None:
            self.start()
        page = self._context.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60_000)
        return page.screenshot(type="png")

    def close(self) -> None:
        try:
            if self._context is not None:
                self._context.close()
        finally:
            if self._playwright is not None:
                self._playwright.stop()
            self._context = None
            self._playwright = None
