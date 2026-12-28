#!/usr/bin/env bash
# Bootstrap a local dev environment without secrets (spec: no committed secrets).
set -euo pipefail
cd "$(dirname "$0")/.."
echo "==> Python"; python3 --version
echo "==> Backend deps (optional extras)"; python3 -m pip install -e ".[dev,backend]" ||   echo "Skipped automated install (offline?) — run: python3 -m pip install -e '.[dev,backend]'"
echo "==> Frontend deps"; (cd frontend && npm install --no-audit --no-fund) ||   echo "Skipped frontend install — run manually when online"
echo "==> Copy env example (never overwrite real .env)"
[ -f .env ] || cp .env.example .env
echo "Done. Start dev stack with: docker compose up (or make dev)"
