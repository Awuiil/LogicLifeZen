@echo off
chcp 65001 >nul
setlocal
rem 一键启动：天气穿衣指南服务
cd /d "%~dp0"

rem ---------- 1. 检查 .env ----------
if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo [提示] 已根据 .env.example 生成 .env，请填好其中的配置后重新运行本脚本。
    ) else (
        echo [错误] 未找到 .env 和 .env.example。
    )
    goto :fail
)

rem ---------- 2. 检查 / 安装 uv ----------
where uv >nul 2>nul
if errorlevel 1 (
    if exist "%USERPROFILE%\.local\bin\uv.exe" (
        set "PATH=%USERPROFILE%\.local\bin;%PATH%"
    ) else (
        echo [信息] 未检测到 uv，正在安装...
        powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
        if errorlevel 1 (
            echo [错误] uv 安装失败，请手动安装：https://docs.astral.sh/uv/getting-started/installation/
            goto :fail
        )
        set "PATH=%USERPROFILE%\.local\bin;%PATH%"
    )
)

rem ---------- 3. 安装依赖（含 Python 3.12）----------
echo [信息] 正在同步依赖...
uv sync
if errorlevel 1 (
    echo [错误] 依赖安装失败。
    goto :fail
)

rem ---------- 4. 启动服务 ----------
echo.
echo [信息] 服务启动中：http://127.0.0.1:8000
echo        接口示例：http://127.0.0.1:8000/weather?location=杭州
echo        接口文档：http://127.0.0.1:8000/docs
echo        按 Ctrl+C 停止服务
echo.
uv run app
if errorlevel 1 goto :fail
exit /b 0

:fail
echo.
pause
exit /b 1
