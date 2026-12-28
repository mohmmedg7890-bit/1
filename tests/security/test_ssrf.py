import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

"""SSRF/navigation policy: only allowlisted hosts are reachable by agents."""
import unittest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from desktop.browser_agent.navigation import NavigationPolicy


class TestSsrfPolicy(unittest.TestCase):
    def setUp(self):
        self.policy = NavigationPolicy()

    def test_official_hosts_allowed(self):
        self.assertTrue(self.policy.allows("https://zatca.gov.sa/portal"))
        self.assertTrue(self.policy.allows("https://sub.gov.sa/x"))

    def test_arbitrary_hosts_denied(self):
        self.assertFalse(self.policy.allows("https://evil.example/phish"))
        self.assertFalse(self.policy.allows("http://127.0.0.1/admin"))
        self.assertFalse(self.policy.allows("http://169.254.169.254/latest/meta-data/"))
        self.assertFalse(self.policy.allows("file:///etc/passwd"))


if __name__ == "__main__":
    unittest.main()
