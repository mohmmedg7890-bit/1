import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

import unittest

from desktop.abu_ali_browser.security.policy import NavigationBlocked, NavigationPolicy


class TestNavigationPolicy(unittest.TestCase):
    def setUp(self):
        self.policy = NavigationPolicy()

    def test_official_hosts_allowed(self):
        self.assertTrue(self.policy.allows("https://zatca.gov.sa/portal"))
        self.assertTrue(self.policy.allows("https://sub.example.gov.sa/x"))

    def test_arbitrary_hosts_denied(self):
        self.assertFalse(self.policy.allows("https://evil.example/phish"))
        self.assertFalse(self.policy.allows("http://127.0.0.1/admin"))
        self.assertFalse(self.policy.allows("http://192.168.1.1/router"))
        self.assertFalse(self.policy.allows("http://169.254.169.254/latest/meta-data/"))

    def test_non_http_schemes_denied(self):
        self.assertFalse(self.policy.allows("file:///etc/passwd"))
        self.assertFalse(self.policy.allows("ftp://zatca.gov.sa/x"))

    def test_explicit_allowlist(self):
        policy = NavigationPolicy(allowed_hosts={"portal.example.com"})
        self.assertTrue(policy.allows("https://portal.example.com/home"))

    def test_assert_allowed_raises(self):
        with self.assertRaises(NavigationBlocked):
            self.policy.assert_allowed("https://evil.example/")


if __name__ == "__main__":
    unittest.main()
