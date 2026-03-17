#!/usr/bin/env bash
# startup.sh — end-to-end bootstrap + launch (macOS/Linux)
# Usage: bash scripts/startup.sh

set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo ""
echo "============================================================"
echo "  Smart Object Counter — Full Startup"
echo "============================================================"

echo ""
echo "[1/2] Running setup workflow..."
bash scripts/setup.sh

echo ""
echo "[2/2] Launching backend and frontend..."
source venv/bin/activate
(
  cd backend
  uvicorn app.main:app --reload --port 8000
) &
BACKEND_PID=$!

npm run dev &
FRONTEND_PID=$!

echo ""
echo "Startup complete."
echo "Backend:  http://127.0.0.1:8000"
echo "Frontend: http://127.0.0.1:5173"
echo "PIDs: backend=$BACKEND_PID frontend=$FRONTEND_PID"

echo ""
echo "Press Ctrl+C to stop both servers."
trap 'kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true; exit 0' INT TERM
wait
