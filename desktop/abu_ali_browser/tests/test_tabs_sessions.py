import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

import tempfile
import unittest

from desktop.abu_ali_browser.session_manager.store import SessionStore
from desktop.abu_ali_browser.tabs_manager.registry import TabRegistry


class TestTabs(unittest.TestCase):
    def test_crud_and_activation(self):
        reg = TabRegistry()
        t1 = reg.create(url="https://zatca.gov.sa/a")
        t2 = reg.create(url="https://zatca.gov.sa/b")
        self.assertEqual(reg.active_tab_id, t2.id)
        reg.activate(t1.id)
        self.assertEqual(reg.active_tab_id, t1.id)
        reg.close(t1.id)
        self.assertEqual(reg.get(t1.id).status, "closed")
        self.assertEqual(len(reg.list()), 1)

    def test_max_tabs_guard(self):
        reg = TabRegistry(max_tabs=2)
        reg.create()
        reg.create()
        with self.assertRaises(RuntimeError):
            reg.create()


class TestSessions(unittest.TestCase):
    def test_create_attach_persist(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = SessionStore(root=tmp)
            session = store.create("demo")
            store.attach_tab(session.id, "tab-1")
            self.assertIn("tab-1", session.tab_ids)
            reloaded = SessionStore(root=tmp)
            again = reloaded.get(session.id)
            self.assertEqual(again.name, "demo")
            self.assertIn("tab-1", again.tab_ids)


if __name__ == "__main__":
    unittest.main()
