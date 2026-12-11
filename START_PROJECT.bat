@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"

echo ============================================================================
echo   EDI Multi-Agent Verification Architecture - One-Click Launcher
echo ============================================================================
echo.

:: 1. Check Python
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    echo         Please install Python 3.10+ and re-run START_PROJECT.bat.
    pause
    exit /b 1
)
for /f "delims=" %%v in ('python --version 2^>^&1') do set "PY_VER=%%v"
echo [OK] Found !PY_VER!

:: 2. Check Node.js & npm
where node >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js is not installed or not in PATH.
    echo         Please install Node.js 18+ and re-run START_PROJECT.bat.
    pause
    exit /b 1
)
for /f "delims=" %%v in ('node --version 2^>^&1') do set "NODE_VER=%%v"
echo [OK] Found Node.js !NODE_VER!

where npm >nul 2>&1
if errorlevel 1 (
    echo [ERROR] npm is not installed or not in PATH.
    pause
    exit /b 1
)

:: 3. Check backend dependencies (do not auto-install)
python -c "import fastapi, uvicorn, pydantic, httpx, dotenv, PIL, google.genai" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Missing required Python backend dependencies.
    echo         Please run: pip install -r backend\requirements.txt
    pause
    exit /b 1
)
echo [OK] Backend Python dependencies verified.

:: 4. Check frontend dependencies (do not auto-install)
if not exist "frontend\node_modules" (
    echo [ERROR] Frontend dependencies not found in frontend\node_modules.
    echo         Please run: cd frontend ^&^& npm install
    pause
    exit /b 1
)
echo [OK] Frontend Node dependencies verified.

:: 5. Check backend\.env (preserve existing file)
if exist "backend\.env" (
    echo [OK] Using existing backend\.env configuration.
) else (
    echo [WARN] backend\.env not found. Backend will run in Local Deterministic Fallback mode unless a key is set in UI.
)
echo.

:: 6. Check if port 8000 is already in use
set "BACKEND_RUNNING=0"
for /f "tokens=5" %%a in ('netstat -ano 2^>nul ^| findstr /R ":8000 .*LISTENING"') do set "BACKEND_RUNNING=1"

if "!BACKEND_RUNNING!"=="1" (
    echo [INFO] Port 8000 is already in use. Assuming FastAPI backend is already running.
) else (
    echo [START] Launching FastAPI Backend on http://localhost:8000 ...
    start "EDI Backend (FastAPI :8000)" cmd /k "cd /d "%~dp0" && python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000"
)

:: 7. Check if port 5173 is already in use
set "FRONTEND_RUNNING=0"
for /f "tokens=5" %%a in ('netstat -ano 2^>nul ^| findstr /R ":5173 .*LISTENING"') do set "FRONTEND_RUNNING=1"

if "!FRONTEND_RUNNING!"=="1" (
    echo [INFO] Port 5173 is already in use. Assuming React/Vite frontend is already running.
) else (
    echo [START] Launching React/Vite Frontend on http://localhost:5173 ...
    start "EDI Frontend (Vite :5173)" cmd /k "cd /d "%~dp0frontend" && npm run dev"
)

:: 8. Wait for servers and open browser
echo.
echo [WAIT] Waiting for services to initialize...
timeout /t 4 /nobreak >nul

echo [OPEN] Opening http://localhost:5173 in your default browser...
start "" "http://localhost:5173"

echo.
echo ============================================================================
echo   Both services are running!
echo   - Frontend : http://localhost:5173
echo   - Backend  : http://localhost:8000 (Docs: http://localhost:8000/docs)
echo   To stop both services safely, double-click STOP_PROJECT.bat
echo ============================================================================
echo.
pause
exit /b 0
