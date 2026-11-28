#!/usr/bin/env bash
# Starts backend (:8000) and frontend (:3000) for local development.
set -euo pipefail
cd "$(dirname "$0")/.."
trap 'kill 0' EXIT
(cd backend && .venv/bin/uvicorn app.main:app --port 8000) &
(cd frontend && BACKEND_URL=http://localhost:8000 npm run dev) &
wait
