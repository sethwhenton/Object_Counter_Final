#!/usr/bin/env bash
# setup.sh — One-command project setup (macOS / Linux)
# Usage: bash scripts/setup.sh

set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo ""
echo "============================================================"
echo "  Smart Object Counter — Project Setup"
echo "============================================================"

# ─── 1. Python virtual environment ───────────────────────────────
echo ""
echo "[1/9] Creating Python virtual environment…"
python3 -m venv venv
source venv/bin/activate
echo "       venv created and activated"

# ─── 2. Python dependencies ───────────────────────────────────────
echo ""
echo "[2/9] Installing Python dependencies…"
pip install --upgrade pip -q
pip install -r backend/requirements.txt
echo "       Python packages installed"

# ─── 3. Node dependencies ─────────────────────────────────────────
echo ""
echo "[3/9] Installing Node.js dependencies…"
npm install
echo "       npm packages installed"

# ─── 4. Create required directories ──────────────────────────────
echo ""
echo "[4/9] Creating required directories…"
mkdir -p db
mkdir -p backend/uploads/training
mkdir -p models/sam models/bert models/safety models/user_models
echo "       Directories ready"

# ─── 5. Download AI models ────────────────────────────────────────
echo ""
echo "[5/9] Downloading AI model weights (this may take a while)…"
python scripts/download_models.py

# ─── 6. Initialise database ───────────────────────────────────────
echo ""
echo "[6/9] Initialising SQLite database…"
python backend/app/db/init_db.py
echo "       Database initialised"

# ─── 7. Verify model integrity ────────────────────────────────────
echo ""
echo "[7/9] Verifying downloaded models…"
python scripts/verify_models.py
echo "       Models verified"

# ─── 8. Build safety image embeddings ─────────────────────────────
echo ""
echo "[8/9] Building safety image embeddings from local dataset…"
python scripts/build_safety_image_embeddings.py
echo "       Safety image embeddings built"

# ─── 9. Pipeline sanity test (rabbits) ───────────────────────────
echo ""
echo "[9/9] Running rabbit pipeline sanity test…"
python scripts/test_pipeline_rabbits.py
echo "       Rabbit pipeline sanity test passed"

echo ""
echo "============================================================"
echo "  Setup complete!"
echo ""
echo "  Start the app:"
echo ""
echo "  Terminal 1 (backend):"
echo "    source venv/bin/activate"
echo "    cd backend"
echo "    uvicorn app.main:app --reload --port 8000"
echo ""
echo "  Terminal 2 (frontend):"
echo "    npm run dev"
echo ""
echo "  Then open: http://localhost:5173"
echo "============================================================"
echo ""
