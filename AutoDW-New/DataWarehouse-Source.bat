@echo off
setlocal enabledelayedexpansion

set "BASE_DIR=%~dp0"
set "BACKEND_DIR=%BASE_DIR%backend"
set "FRONTEND_DIR=%BASE_DIR%frontend"
set "BACKEND_URL=http://localhost:8000"
set "FRONTEND_URL=http://localhost:5173"

echo ================================================
echo   AutoDW-New - Source Startup Script
echo ================================================
echo.

echo [1/5] Checking source layout and tools...
if not exist "%BACKEND_DIR%\app\main.py" (
    echo Backend entry not found: "%BACKEND_DIR%\app\main.py"
    goto :failed
)

if not exist "%FRONTEND_DIR%\package.json" (
    echo Frontend package file not found: "%FRONTEND_DIR%\package.json"
    goto :failed
)

where python >nul 2>&1
if %errorlevel% equ 0 (
    set "PYTHON_CMD=python"
) else (
    where py >nul 2>&1
    if !errorlevel! equ 0 (
        set "PYTHON_CMD=py -3"
    ) else (
        echo Python was not found in PATH.
        goto :failed
    )
)

where npm.cmd >nul 2>&1
if %errorlevel% equ 0 (
    set "NPM_CMD=npm.cmd"
) else (
    where npm >nul 2>&1
    if !errorlevel! equ 0 (
        set "NPM_CMD=npm"
    ) else (
        echo npm was not found in PATH.
        goto :failed
    )
)

if not exist "%FRONTEND_DIR%\node_modules" (
    echo Frontend dependencies are missing.
    echo Please run "npm install" in "%FRONTEND_DIR%" first.
    goto :failed
)

echo.
echo [2/5] Checking port status...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000 ^| findstr LISTENING') do (
    echo Port 8000 is in use, killing PID: %%a
    taskkill /F /PID %%a >nul 2>&1
)

for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5173 ^| findstr LISTENING') do (
    echo Port 5173 is in use, killing PID: %%a
    taskkill /F /PID %%a >nul 2>&1
)

timeout /t 2 /nobreak >nul

echo.
echo [3/5] Starting backend source service...
start "AutoDW-New Backend" cmd /k "cd /d ""%BACKEND_DIR%"" && %PYTHON_CMD% start.py"

echo Waiting for backend health check...
set "BACKEND_READY="
for /l %%i in (1,1,20) do (
    powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $response = Invoke-WebRequest -UseBasicParsing '%BACKEND_URL%/api/standards' -TimeoutSec 2; if ($response.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }" >nul 2>&1
    if !errorlevel! equ 0 (
        set "BACKEND_READY=1"
        goto :backend_ready
    )
    timeout /t 1 /nobreak >nul
)

:backend_ready
if not defined BACKEND_READY (
    echo Backend did not become ready at %BACKEND_URL%.
    echo Please check the "AutoDW-New Backend" window for the startup error.
    goto :failed
)

echo [4/5] Starting frontend source service...
start "AutoDW-New Frontend" cmd /k "cd /d ""%FRONTEND_DIR%"" && %NPM_CMD% run dev"

timeout /t 5 /nobreak >nul

echo [5/5] Opening browser...
start %FRONTEND_URL%

echo.
echo ================================================
echo   Source services started.
echo   Frontend: %FRONTEND_URL%
echo   Backend:  %BACKEND_URL%
echo ================================================
pause
exit /b 0

:failed
echo.
echo Startup aborted. Please fix the message above and run this script again.
pause
exit /b 1
