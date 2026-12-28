import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

import unittest

from desktop.abu_ali_browser.browser_core.engine import OfflineEngine
from desktop.abu_ali_browser.diagnostic_mode.diagnostics import diagnose_html, diagnose_url

LOGIN = """<html><head><title>دخول</title></head><body>
<form><input name="password" type="password" required></form></body></html>"""

CONTENT = """<html><head><title>أهلاً</title></head><body>
<h1>مرحبا بكم</h1><p>محتوى تعريفي طويل نسبياً لاختبار عد الكلمات في التشخيص دون اتصال.</p></body></html>"""


class TestDiagnosticsOffline(unittest.TestCase):
    def test_login_page_report(self):
        report = diagnose_html(LOGIN, url="https://zatca.gov.sa/login")
        self.assertEqual(report.kind, "login")
        self.assertTrue(report.policy_allows)
        self.assertTrue(report.diagnosis.requires_human)
        self.assertEqual(report.forms_count, 1)

    def test_content_page_report(self):
        report = diagnose_html(CONTENT, url="https://zatca.gov.sa/home")
        self.assertEqual(report.kind, "content")
        self.assertGreater(report.main_text_words, 0)

    def test_offline_engine_url_lookup(self):
        engine = OfflineEngine()
        engine.register("https://zatca.gov.sa/a", CONTENT)
        report = diagnose_url(engine, "https://zatca.gov.sa/a")
        self.assertEqual(report.kind, "content")
        with self.assertRaises(LookupError):
            engine.get("https://zatca.gov.sa/missing")


if __name__ == "__main__":
    unittest.main()
