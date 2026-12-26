@echo off
chcp 65001 >nul
setlocal
rem One-click start: weather and dressing guide service
cd /d "%~dp0"

rem ---------- 1. Check .env ----------
if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo [NOTE] Created .env from .env.example. Fill in the settings and run this script again.
    ) else (
        echo [ERROR] Neither .env nor .env.example was found.
    )
    goto :fail
)

rem ---------- 2. Check / install uv ----------
where uv >nul 2>nul
if errorlevel 1 (
    if exist "%USERPROFILE%\.local\bin\uv.exe" (
        set "PATH=%USERPROFILE%\.local\bin;%PATH%"
    ) else (
        echo [INFO] uv not found, installing...
        powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
        if errorlevel 1 (
            echo [ERROR] Failed to install uv. Install it manually: https://docs.astral.sh/uv/getting-started/installation/
            goto :fail
        )
        set "PATH=%USERPROFILE%\.local\bin;%PATH%"
    )
)

rem ---------- 3. Install dependencies (including Python 3.12) ----------
echo [INFO] Syncing dependencies...
uv sync
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies.
    goto :fail
)

rem ---------- 4. Start the service ----------
echo.
echo [INFO] Starting service: http://127.0.0.1:8000
echo        Example:  http://127.0.0.1:8000/weather?location=Hangzhou
echo        API docs: http://127.0.0.1:8000/docs
echo        Press Ctrl+C to stop
echo.
uv run app
if errorlevel 1 goto :fail
exit /b 0

:fail
echo.
pause
exit /b 1
