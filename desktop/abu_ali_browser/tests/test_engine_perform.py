"""Unit tests for PlaywrightEngine.perform dispatch and launch args.

No live browser needed: a fake page/context records the driver calls.
The live path is exercised separately against a real Chromium when
ABU_ALI_CHROMIUM_PATH is available (see the live smoke checks).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

import unittest
from unittest import mock

from desktop.abu_ali_browser.automation_engine.plans import ActionPlan
from desktop.abu_ali_browser.browser_core.engine import (
    BrowserUnavailableError,
    PlaywrightEngine,
    build_launch_args,
)


class _FakeKeyboard:
    def __init__(self, calls):
        self._calls = calls

    def press(self, key):
        self._calls.append(("press", key))


class _FakePage:
    def __init__(self, url="about:blank"):
        self.url = url
        self._title = "Fake"
        self.calls = []
        self.keyboard = _FakeKeyboard(self.calls)
        self._closed = False

    def is_closed(self):
        return self._closed

    def close(self):
        self._closed = True

    def goto(self, url, **kwargs):
        self.calls.append(("goto", url))
        self.url = url

    def fill(self, selector, value):
        self.calls.append(("fill", selector, value))

    def click(self, selector):
        self.calls.append(("click", selector))

    def set_input_files(self, selector, value):
        self.calls.append(("set_input_files", selector, value))

    def title(self):
        return self._title


class _FakeContext:
    def __init__(self):
        self.pages = []

    def new_page(self):
        page = _FakePage()
        self.pages.append(page)
        return page


def _engine_with(page_url="about:blank"):
    engine = object.__new__(PlaywrightEngine)
    engine.headless = True
    engine._context = _FakeContext()
    engine._page = _FakePage(url=page_url)
    engine._playwright = None
    engine._browser = None
    return engine, engine._page


class TestPerform(unittest.TestCase):
    def test_fill_dispatch(self):
        engine, page = _engine_with()
        plan = ActionPlan(kind="fill", target_url="https://x.test/form", selector="#n", value="v1")
        out = engine.perform(plan)
        self.assertIn(("goto", "https://x.test/form"), page.calls)
        self.assertIn(("fill", "#n", "v1"), page.calls)
        self.assertEqual(out["url"], "https://x.test/form")

    def test_fill_and_submit_presses_enter(self):
        engine, page = _engine_with(page_url="https://x.test/form")
        plan = ActionPlan(kind="fill_and_submit", selector="#n", value="v1")
        engine.perform(plan)
        self.assertIn(("fill", "#n", "v1"), page.calls)
        self.assertIn(("press", "Enter"), page.calls)

    def test_click_and_upload_dispatch(self):
        engine, page = _engine_with()
        engine.perform(ActionPlan(kind="click", selector="#go"))
        engine.perform(ActionPlan(kind="upload", selector="input[type=file]", value="/tmp/f.pdf"))
        self.assertIn(("click", "#go"), page.calls)
        self.assertIn(("set_input_files", "input[type=file]", "/tmp/f.pdf"), page.calls)

    def test_missing_selector_refused(self):
        engine, _page = _engine_with()
        with self.assertRaises(BrowserUnavailableError):
            engine.perform(ActionPlan(kind="fill", value="v"))

    def test_unsupported_kind_refused(self):
        engine, _page = _engine_with()
        with self.assertRaises(BrowserUnavailableError):
            engine.perform(ActionPlan(kind="teleport", selector="#x"))

    def test_current_page_recreated_when_closed(self):
        engine, page = _engine_with()
        page._closed = True
        fresh = engine._current_page()
        self.assertIsNot(fresh, page)
        self.assertFalse(fresh.is_closed())


class TestLaunchArgsAndRequire(unittest.TestCase):
    def test_no_sandbox_args_via_env(self):
        with mock.patch.dict(os.environ, {"ABU_ALI_BROWSER_NO_SANDBOX": "1"}):
            args = build_launch_args("/tmp/prof", headless=True)
        self.assertIn("--no-sandbox", args)
        self.assertIn("--disable-dev-shm-usage", args)
        self.assertIn("--headless=new", args)

    def test_bogus_chromium_env_path_refused(self):
        engine = object.__new__(PlaywrightEngine)
        with mock.patch.dict(os.environ, {"ABU_ALI_CHROMIUM_PATH": "/nonexistent/chrome-xyz"}):
            with self.assertRaises(BrowserUnavailableError):
                engine._require()


if __name__ == "__main__":
    unittest.main()
