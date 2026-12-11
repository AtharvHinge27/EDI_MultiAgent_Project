@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"

echo ============================================================================
echo   EDI Multi-Agent Verification Architecture - Stop Services
echo ============================================================================
echo.

set "STOPPED_ANY=0"

for %%P in (8000 5173) do (
    for /f "tokens=5" %%a in ('netstat -ano 2^>nul ^| findstr /R ":%%P .*LISTENING"') do (
        if not "%%a"=="0" (
            echo [STOP] Stopping process PID %%a listening on port %%P...
            taskkill /F /T /PID %%a >nul 2>&1
            if not errorlevel 1 (
                set "STOPPED_ANY=1"
            )
        )
    )
)

if "!STOPPED_ANY!"=="0" (
    echo [INFO] No running services found on ports 8000 or 5173.
) else (
    echo [OK] Services on ports 8000 and 5173 have been stopped.
)

echo.
pause
exit /b 0
