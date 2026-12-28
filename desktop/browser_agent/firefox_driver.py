"""Firefox (geckodriver) driver factory — lazy and honest about absence."""
from __future__ import annotations
import os
import shutil


def selenium_available() -> bool:
    try:
        import selenium  # noqa: F401
        return True
    except ImportError:
        return False


def geckodriver_available() -> bool:
    return shutil.which("geckodriver") is not None


def create_driver(headless: bool = False, profile_dir: str | None = None):
    """Returns a selenium Firefox WebDriver or raises RuntimeError with
    remediation steps (never silently degrades to another browser)."""
    if not selenium_available():
        raise RuntimeError("selenium is not installed; install the desktop extras to enable live browsing")
    if not geckodriver_available():
        raise RuntimeError("geckodriver not found on PATH; install Firefox + geckodriver for the local agent")
    from selenium import webdriver
    from selenium.webdriver.firefox.options import Options

    options = Options()
    if headless:
        options.add_argument("--headless")
    profile = profile_dir or os.environ.get("ABU_ALI_BROWSER_PROFILE", "")
    if profile:
        options.add_argument("-profile")
        options.add_argument(profile)
    return webdriver.Firefox(options=options)
