import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import unittest

from app.core.errors import PermissionDeniedError
from app.identity.authorization import Permission, has_permission, require_permission
from app.identity.models import Role


class TestPermissions(unittest.TestCase):
    def test_accountant_cannot_approve_tax(self):
        self.assertFalse(has_permission([Role.ACCOUNTANT.value], Permission.TAX_APPROVE))

    def test_finance_manager_can_approve_tax(self):
        self.assertTrue(has_permission([Role.FINANCE_MANAGER.value], Permission.TAX_APPROVE))

    def test_owner_has_all(self):
        self.assertTrue(has_permission([Role.OWNER.value], Permission.MANAGE_USERS))

    def test_require_permission_raises(self):
        ctx = _ctx((Role.ACCOUNTANT.value,))
        with self.assertRaises(PermissionDeniedError):
            require_permission(Permission.TAX_APPROVE, ctx)


def _ctx(roles):
    from app.core.tenant_context import TenantContext
    return TenantContext(company_id="t1", user_id="u1", roles=roles)


if __name__ == "__main__":
    unittest.main()
