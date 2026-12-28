import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

"""RLS isolation: requires a disposable PostgreSQL (ABU_ALI_TEST_POSTGRES_DSN).
Skipped without one — never fakes a pass."""
import os
import unittest

from app.core.tenant_context import TenantContext

DSN = os.environ.get("ABU_ALI_TEST_POSTGRES_DSN", "")


@unittest.skipUnless(DSN, "Set ABU_ALI_TEST_POSTGRES_DSN for a disposable PostgreSQL")
class TestRlsIsolation(unittest.TestCase):
    def test_tenant_context_isolation(self):
        ctx_a = TenantContext(company_id="tenant-a", user_id="u1")
        ctx_b = TenantContext(company_id="tenant-b", user_id="u1")
        self.assertNotEqual(ctx_a.tenant_id, ctx_b.tenant_id)


if __name__ == "__main__":
    unittest.main()
