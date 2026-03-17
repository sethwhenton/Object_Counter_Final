@echo off
REM setup.bat — One-command project setup (Windows)
REM Usage: scripts\setup.bat

cd /d "%~dp0.."
set ROOT=%CD%

echo.
echo ============================================================
echo   Smart Object Counter — Project Setup
echo ============================================================

REM ─── 1. Python virtual environment ───────────────────────────────
echo.
echo [1/9] Creating Python virtual environment...
python -m venv venv
call venv\Scripts\activate.bat
echo        OK: venv created and activated

REM ─── 2. Python dependencies ───────────────────────────────────────
echo.
echo [2/9] Installing Python dependencies...
pip install --upgrade pip -q
pip install -r backend\requirements.txt
echo        OK: Python packages installed

REM ─── 3. Node dependencies ─────────────────────────────────────────
echo.
echo [3/9] Installing Node.js dependencies...
npm install
echo        OK: npm packages installed

REM ─── 4. Create required directories ──────────────────────────────
echo.
echo [4/9] Creating required directories...
if not exist "db" mkdir db
if not exist "backend\uploads\training" mkdir backend\uploads\training
if not exist "models\sam"         mkdir models\sam
if not exist "models\bert"        mkdir models\bert
if not exist "models\safety"      mkdir models\safety
if not exist "models\user_models" mkdir models\user_models
echo        OK: Directories ready

REM ─── 5. Download AI models ────────────────────────────────────────
echo.
echo [5/9] Downloading AI model weights (this may take a while)...
python scripts\download_models.py
if errorlevel 1 (
    echo        ERROR: Model download failed. Check your internet connection.
    pause
    exit /b 1
)

REM ─── 6. Initialise database ───────────────────────────────────────
echo.
echo [6/9] Initialising SQLite database...
python backend\app\db\init_db.py
echo        OK: Database initialised

REM ─── 7. Verify model integrity ────────────────────────────────────
echo.
echo [7/9] Verifying downloaded models...
python scripts\verify_models.py
if errorlevel 1 (
    echo        ERROR: Model verification failed.
    pause
    exit /b 1
)
echo        OK: Models verified

REM ─── 8. Build safety image embeddings ─────────────────────────────
echo.
echo [8/9] Building safety image embeddings from local dataset...
python scripts\build_safety_image_embeddings.py
if errorlevel 1 (
    echo        ERROR: Safety image embedding build failed.
    pause
    exit /b 1
)
echo        OK: Safety image embeddings built

REM ─── 9. Pipeline sanity test (rabbits) ───────────────────────────
echo.
echo [9/9] Running rabbit pipeline sanity test...
python scripts\test_pipeline_rabbits.py
if errorlevel 1 (
    echo        ERROR: Rabbit pipeline sanity test failed.
    pause
    exit /b 1
)
echo        OK: Rabbit pipeline sanity test passed

echo.
echo ============================================================
echo   Setup complete!
echo.
echo   Start the app:
echo.
echo   Terminal 1 (backend):
echo     venv\Scripts\activate
echo     cd backend
echo     uvicorn app.main:app --reload --port 8000
echo.
echo   Terminal 2 (frontend):
echo     npm run dev
echo.
echo   Then open: http://localhost:5173
echo ============================================================
echo.
if /I "%NO_PAUSE%"=="1" goto :eof
pause
