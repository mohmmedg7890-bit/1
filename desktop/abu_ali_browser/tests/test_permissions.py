import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

import unittest

from desktop.abu_ali_browser.permissions.engine import PermissionEngine
from desktop.abu_ali_browser.permissions.kill_switch import KillSwitch
from desktop.abu_ali_browser.permissions.models import ALLOW, NEEDS_APPROVAL
from desktop.abu_ali_browser.permissions.tickets import TicketStore
from desktop.abu_ali_browser.security.policy import NavigationPolicy


class TestPermissions(unittest.TestCase):
    def setUp(self):
        self.engine = PermissionEngine(NavigationPolicy())

    def test_readonly_allowed_on_official_host(self):
        result = self.engine.check("diagnose", "https://zatca.gov.sa/x")
        self.assertEqual(result.decision, ALLOW)

    def test_state_changing_needs_approval_without_grant(self):
        result = self.engine.check("fill_and_submit", "https://zatca.gov.sa/form")
        self.assertEqual(result.decision, NEEDS_APPROVAL)

    def test_grant_allows(self):
        self.engine.grant("fill_and_submit", "*.gov.sa", "cfo")
        result = self.engine.check("fill_and_submit", "https://zatca.gov.sa/form")
        self.assertEqual(result.decision, ALLOW)

    def test_blocked_host_denied_even_readonly(self):
        result = self.engine.check("diagnose", "https://evil.example/x")
        self.assertEqual(result.decision, "deny")


class TestTickets(unittest.TestCase):
    def test_issue_consume_single_use(self):
        store = TicketStore()
        ticket = store.issue("hash-1", "cfo", ttl_seconds=300)
        self.assertTrue(store.peek(ticket.id, "hash-1"))
        self.assertTrue(store.consume(ticket.id, "hash-1"))
        self.assertFalse(store.consume(ticket.id, "hash-1"))  # single use

    def test_wrong_hash_rejected(self):
        store = TicketStore()
        ticket = store.issue("hash-1", "cfo")
        self.assertFalse(store.consume(ticket.id, "hash-2"))

    def test_expired_ticket_rejected(self):
        store = TicketStore()
        ticket = store.issue("hash-1", "cfo", ttl_seconds=-1)
        self.assertFalse(store.peek(ticket.id, "hash-1"))


class TestKillSwitch(unittest.TestCase):
    def test_global_trip_blocks(self):
        switch = KillSwitch()
        switch.trip("global")
        self.assertTrue(switch.is_blocked("navigate", "zatca.gov.sa"))
        switch.reset("global")
        self.assertFalse(switch.is_blocked("navigate", "zatca.gov.sa"))


if __name__ == "__main__":
    unittest.main()
