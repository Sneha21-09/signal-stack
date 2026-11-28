#!/usr/bin/env bash
# One-time setup on macOS (Apple Silicon or Intel). Requires Homebrew.
set -euo pipefail
cd "$(dirname "$0")/.."
command -v python3.12 >/dev/null || brew install python@3.12
command -v node >/dev/null || brew install node
[ -f .env ] || cp .env.example .env
python3.12 -m venv backend/.venv
backend/.venv/bin/pip install -q --upgrade pip
backend/.venv/bin/pip install -q -r backend/requirements.txt
(cd backend && .venv/bin/alembic upgrade head)
(cd frontend && npm install --no-audit --no-fund)
echo "Done. Optional local AI:  brew install ollama && ollama serve & ollama pull llama3.1:8b"
echo "Start the app with:       ./scripts/start.sh"
