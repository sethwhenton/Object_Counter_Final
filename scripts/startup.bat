@echo off
REM startup.bat — end-to-end bootstrap + launch (Windows)
REM Usage: scripts\startup.bat

cd /d "%~dp0.."
set ROOT=%CD%

echo.
echo ============================================================
echo   Smart Object Counter — Full Startup
echo ============================================================

echo.
echo [1/2] Running setup workflow...
set NO_PAUSE=1
call scripts\setup.bat
if errorlevel 1 (
  echo.
  echo Startup aborted: setup failed.
  exit /b 1
)

echo.
echo [2/2] Launching backend and frontend in separate terminals...
start "Smart Counter Backend" cmd /k "cd /d %ROOT% && call venv\Scripts\activate.bat && cd backend && uvicorn app.main:app --reload --port 8000"
start "Smart Counter Frontend" cmd /k "cd /d %ROOT% && npm run dev"

echo.
echo Startup complete.
echo Backend:  http://127.0.0.1:8000
echo Frontend: http://127.0.0.1:5173
