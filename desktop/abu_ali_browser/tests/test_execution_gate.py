import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

import unittest

from desktop.abu_ali_browser.automation_engine.plans import ActionPlan
from desktop.abu_ali_browser.automation_engine.preview import build_preview
from desktop.abu_ali_browser.execution_mode.gate import ExecutionGate
from desktop.abu_ali_browser.page_analyzer.analyzer import analyze_html
from desktop.abu_ali_browser.permissions.engine import PermissionEngine
from desktop.abu_ali_browser.permissions.kill_switch import KillSwitch
from desktop.abu_ali_browser.permissions.models import ALLOW, DENY, NEEDS_APPROVAL
from desktop.abu_ali_browser.permissions.tickets import TicketStore
from desktop.abu_ali_browser.security.policy import NavigationPolicy

CAPTCHA = "<html><body><div class=g-recaptcha></div>complete the captcha</body></html>"


class TestExecutionGate(unittest.TestCase):
    def setUp(self):
        self.policy = NavigationPolicy()
        self.engine = PermissionEngine(self.policy)
        self.tickets = TicketStore()
        self.gate = ExecutionGate(self.engine, KillSwitch(), self.tickets)

    def test_readonly_allowed(self):
        plan = ActionPlan(kind="navigate", target_url="https://zatca.gov.sa/x")
        result = self.gate.authorize(plan, build_preview(plan, policy=self.policy))
        self.assertEqual(result.decision, ALLOW)

    def test_state_changing_without_ticket_needs_approval(self):
        plan = ActionPlan(kind="fill_and_submit", target_url="https://zatca.gov.sa/form")
        result = self.gate.authorize(plan, build_preview(plan, policy=self.policy))
        self.assertIn(result.decision, (NEEDS_APPROVAL, DENY))

    def test_full_path_consumes_ticket_once(self):
        self.engine.grant("fill_and_submit", "*.gov.sa", "cfo")
        plan = ActionPlan(kind="fill_and_submit", target_url="https://zatca.gov.sa/form", text="name")
        preview = build_preview(plan, policy=self.policy)
        ticket = self.tickets.issue(plan.plan_hash(), "cfo")
        result = self.gate.authorize(plan, preview, ticket_id=ticket.id)
        self.assertEqual(result.decision, ALLOW)
        again = self.gate.authorize(plan, preview, ticket_id=ticket.id)
        self.assertNotEqual(again.decision, ALLOW)

    def test_captcha_page_denied(self):
        plan = ActionPlan(kind="navigate", target_url="https://zatca.gov.sa/x")
        diagnosis = analyze_html(CAPTCHA)
        preview = build_preview(plan, diagnosis=diagnosis, policy=self.policy)
        self.assertFalse(preview.allowed)
        result = self.gate.authorize(plan, preview)
        self.assertEqual(result.decision, DENY)

    def test_kill_switch_denied(self):
        self.gate.kill_switch.trip("global")
        plan = ActionPlan(kind="navigate", target_url="https://zatca.gov.sa/x")
        result = self.gate.authorize(plan, build_preview(plan, policy=self.policy))
        self.assertEqual(result.decision, DENY)


if __name__ == "__main__":
    unittest.main()
