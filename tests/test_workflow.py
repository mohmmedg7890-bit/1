import unittest
from datetime import date
from decimal import Decimal

from abu_ali_tax.models import Finding, Severity
from abu_ali_tax.workflow import InvalidTransitionError, TaxReturnWorkflow


def workflow():
    return TaxReturnWorkflow(period_start=date(2026, 10, 1), period_end=date(2026, 10, 31),
                             net_vat_due=Decimal("2250.00"))


ERROR = Finding("INVALID_VAT_NUMBER", Severity.ERROR, "bad vat", "INV-P-002")


class TestWorkflow(unittest.TestCase):
    def test_happy_path_draft_to_archived(self):
        wf = workflow()
        wf.submit_for_review("accountant")
        wf.approve("cfo")
        wf.mark_filed("accountant", filing_reference="ZATCA-REF-1",
                      receipt_reference="RCPT-1", filing_channel="manual_portal")
        wf.archive("accountant")
        self.assertEqual(wf.status.value, "archived")
        self.assertEqual(wf.filing_reference, "ZATCA-REF-1")
        self.assertEqual([a.action for a in wf.history],
                         ["submit_for_review", "approve", "mark_filed", "archive"])

    def test_approval_blocked_by_unresolved_errors(self):
        wf = workflow()
        wf.submit_for_review("accountant")
        with self.assertRaises(InvalidTransitionError):
            wf.approve("cfo", findings=[ERROR])
        self.assertEqual(wf.status.value, "pending_review")

    def test_approval_with_errors_requires_logged_override(self):
        wf = workflow()
        wf.submit_for_review("accountant")
        wf.approve("cfo", findings=[ERROR], override_reason="supplier VAT cert received on paper")
        self.assertEqual(wf.status.value, "approved")
        self.assertIn("override", wf.history[-1].comment)

    def test_reject_requires_reason_and_can_revise(self):
        wf = workflow()
        wf.submit_for_review("accountant")
        with self.assertRaises(InvalidTransitionError):
            wf.reject("cfo", "")
        wf.reject("cfo", "INV-P-002 unsupported")
        wf.revise("accountant")
        self.assertEqual(wf.status.value, "draft")

    def test_automated_return_api_filing_is_blocked(self):
        wf = workflow()
        wf.submit_for_review("accountant")
        wf.approve("cfo")
        with self.assertRaises(InvalidTransitionError):
            wf.mark_filed("accountant", filing_reference="X",
                          filing_channel="zatca_tax_return_api")

    def test_cannot_file_before_approval_or_without_reference(self):
        wf = workflow()
        with self.assertRaises(InvalidTransitionError):
            wf.mark_filed("accountant", filing_reference="X")
        wf.submit_for_review("accountant")
        wf.approve("cfo")
        with self.assertRaises(InvalidTransitionError):
            wf.mark_filed("accountant", filing_reference="  ")

    def test_illegal_transition_rejected(self):
        wf = workflow()
        with self.assertRaises(InvalidTransitionError):
            wf.approve("cfo")  # must submit first


if __name__ == "__main__":
    unittest.main()
