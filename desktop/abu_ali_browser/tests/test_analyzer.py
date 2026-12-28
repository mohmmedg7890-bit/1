import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

import unittest

from desktop.abu_ali_browser.page_analyzer.analyzer import analyze_html, sensitive_fields
from desktop.abu_ali_browser.page_analyzer.dom import read_snapshot

LOGIN = """<html><head><title>تسجيل الدخول</title></head><body>
<form action="/login"><input name="user" type="text">
<input name="password" type="password" required></form></body></html>"""

MFA = """<html><head><title>التحقق</title></head><body>
<p>أدخل رمز التحقق المرسل عبر نفاذ</p>
<input name="otp" type="text"></body></html>"""

CAPTCHA = """<html><head><title>Check</title></head><body>
<div class="g-recaptcha"></div><p>Please complete the captcha to continue</p></body></html>"""

CONTENT = """<html><head><title>فندق أبو علي</title></head><body>
<h1>مرحبا</h1><p>غرف فاخرة بإطلالة على البحر. احجز الآن عبر الموقع.</p></body></html>"""


class TestAnalyzer(unittest.TestCase):
    def test_login_detected(self):
        d = analyze_html(LOGIN)
        self.assertEqual(d.kind, "login")
        self.assertTrue(any("human-only" in r for r in d.requires_human))

    def test_mfa_detected(self):
        d = analyze_html(MFA)
        self.assertEqual(d.kind, "mfa")

    def test_captcha_detected(self):
        d = analyze_html(CAPTCHA)
        self.assertEqual(d.kind, "captcha")

    def test_content_page(self):
        d = analyze_html(CONTENT)
        self.assertEqual(d.kind, "content")
        self.assertEqual(d.requires_human, [])

    def test_empty_page(self):
        self.assertEqual(analyze_html("<html></html>").kind, "empty")

    def test_sensitive_fields(self):
        self.assertIn("password", sensitive_fields(read_snapshot(LOGIN)))
        self.assertIn("otp", sensitive_fields(read_snapshot(MFA)))


if __name__ == "__main__":
    unittest.main()
