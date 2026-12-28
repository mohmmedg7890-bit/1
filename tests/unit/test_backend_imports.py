"""Whole-package import smoke test (E2 tranche 1).

Imports every submodule under backend/app so dead imports, syntax errors
and missing names across all 19 domains fail loudly here instead of at
deploy time. Modules that need an optional third-party package absent
from this environment (fastapi, sqlalchemy, ...) are counted as skipped,
never as passes.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import importlib
import pkgutil
import unittest

import app as app_package

_OPTIONAL_ROOTS = {
    "fastapi", "starlette", "sqlalchemy", "alembic", "psycopg", "psycopg2",
    "pydantic", "httpx", "uvicorn", "celery", "redis", "lxml", "openpyxl",
    "numpy", "pandas",
}


class TestBackendImports(unittest.TestCase):
    def test_every_backend_module_imports(self):
        imported = 0
        failures = []
        skipped = []
        names = [info.name for info in
                 pkgutil.walk_packages(app_package.__path__, prefix="app.")]
        self.assertGreaterEqual(len(names), 340)
        for name in names:
            try:
                importlib.import_module(name)
                imported += 1
            except ModuleNotFoundError as exc:
                root = (exc.name or "").split(".")[0]
                if root in _OPTIONAL_ROOTS:
                    skipped.append((name, exc.name))
                else:
                    failures.append((name, f"missing {exc.name}"))
            except Exception as exc:  # syntax errors, bad imports, ...
                failures.append((name, repr(exc)))
        self.assertEqual(failures, [],
                         f"{len(failures)} backend modules failed to import: {failures[:10]}")
        self.assertGreaterEqual(imported, 300)

    def test_route_table_covers_all_19_modules(self):
        from app.router import MODULE_ROUTERS, build_route_table
        table = build_route_table()
        self.assertEqual(sorted(table.keys()), sorted(MODULE_ROUTERS))
        self.assertEqual(len(table), 19)
        for module_name, handlers in table.items():
            self.assertTrue(handlers, f"{module_name} exposes no handlers")


if __name__ == "__main__":
    unittest.main()
