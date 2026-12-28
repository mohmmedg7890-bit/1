#!/usr/bin/env bash
# Quality gates: tests + migration check + boundary check.
set -euo pipefail
cd "$(dirname "$0")/.."
echo "==> Unit/integration/security tests"
PYTHONPATH=src:backend python3 -m unittest discover -s tests -t . 2>&1 | tail -3
echo "==> Migration chain"
python3 scripts/check_migrations.py
echo "==> Module boundaries"
python3 scripts/check_module_boundaries.py
echo "All quality gates passed."
