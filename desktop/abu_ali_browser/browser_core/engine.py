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


def _sandbox_disabled() -> bool:
    """Chrome's sandbox cannot start as root or in many containers."""
    if os.environ.get("ABU_ALI_BROWSER_NO_SANDBOX") == "1":
        return True
    geteuid = getattr(os, "geteuid", None)
    return bool(geteuid and geteuid() == 0)


def build_launch_args(profile_dir: str, headless: bool = False) -> list[str]:
    """Chromium flags for a persistent-profile launch.

    Adds --no-sandbox/--disable-dev-shm-usage when running as root or
    when ABU_ALI_BROWSER_NO_SANDBOX=1 (containers without user namespaces).
    """
    args = [
        f"--user-data-dir={profile_dir}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-blink-features=AutomationControlled",
    ]
    if _sandbox_disabled():
        args += ["--no-sandbox", "--disable-dev-shm-usage"]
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
        self._page = None
        self._playwright = None

    def _require(self) -> None:
        env_path = os.environ.get("ABU_ALI_CHROMIUM_PATH", "")
        if env_path and not os.path.exists(env_path):
            raise BrowserUnavailableError(f"ABU_ALI_CHROMIUM_PATH does not exist: {env_path}")
        if not playwright_available():
            raise BrowserUnavailableError(
                "Playwright is not installed. Install the chromium extra: "
                "pip install 'abu-ali-browser[chromium]' && playwright install chromium")
        if detect_chromium() is None:
            raise BrowserUnavailableError(
                "No Chromium executable found on PATH. Install Chromium or set ABU_ALI_CHROMIUM_PATH")

    def start(self):
        self._require()
        from playwright.sync_api import sync_playwright

        self._playwright = sync_playwright().start()
        executable = detect_chromium()
        # launch_persistent_context takes user_data_dir as a parameter and
        # Playwright rejects --user-data-dir/--headless inside args.
        launch_args = [a for a in build_launch_args(self.profile_dir, self.headless)
                       if not a.startswith("--headless") and not a.startswith("--user-data-dir")]
        self._context = self._playwright.chromium.launch_persistent_context(
            user_data_dir=self.profile_dir,
            headless=self.headless,
            executable_path=executable or None,
            args=launch_args,
        )
        return self

    def _current_page(self):
        """The retained live page (created lazily, recreated if closed)."""
        if self._context is None:
            self.start()
        if self._page is None or self._page.is_closed():
            self._page = self._context.new_page()
        return self._page

    def get(self, url: str) -> PageSnapshotData:
        page = self._current_page()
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
        page = self._current_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60_000)
        return page.screenshot(type="png")

    def perform(self, plan) -> dict:
        """Live driver hook for automation_engine.executor.

        The execution gate has already authorized the plan (preview +
        permission + consumed ticket); this method only drives Chromium.
        Read-only kinds never reach here — the executor handles them.
        """
        if self._context is None:
            self.start()
        page = self._current_page()
        target = getattr(plan, "target_url", "") or ""
        if target and page.url != target:
            page.goto(target, wait_until="domcontentloaded", timeout=60_000)
        kind = getattr(plan, "kind", "")
        selector = getattr(plan, "selector", "") or ""
        value = getattr(plan, "value", "") or ""
        if kind in ("fill", "fill_and_submit"):
            if not selector:
                raise BrowserUnavailableError(f"{kind} plan has no selector to fill")
            page.fill(selector, value)
            if kind == "fill_and_submit":
                page.keyboard.press("Enter")
        elif kind == "click":
            if not selector:
                raise BrowserUnavailableError("click plan has no selector")
            page.click(selector)
        elif kind == "submit":
            if selector:
                page.click(selector)
            else:
                page.keyboard.press("Enter")
        elif kind == "upload":
            if not selector:
                raise BrowserUnavailableError("upload plan has no selector")
            page.set_input_files(selector, value)
        else:
            raise BrowserUnavailableError(f"PlaywrightEngine.perform does not support kind: {kind!r}")
        return {"url": page.url, "title": page.title()}

    def close(self) -> None:
        try:
            if self._page is not None:
                try:
                    self._page.close()
                except Exception:
                    pass
            if self._context is not None:
                self._context.close()
        finally:
            if self._playwright is not None:
                self._playwright.stop()
            self._context = None
            self._playwright = None
            self._page = None
