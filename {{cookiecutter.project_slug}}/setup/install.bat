@echo off
echo === Installing required dependencies for codebase analysis ===

REM --- Python dependencies ---
echo [1/4] Installing Python packages...
pip install datasketch uncompyle6
if %errorlevel% neq 0 (
    echo [ERROR] pip install failed. Ensure Python and pip are on PATH.
    exit /b 1
)

REM --- .NET decompiler (optional) ---
echo [2/4] Checking for .NET decompiler...
dotnet --version >nul 2>&1
if %errorlevel% equ 0 (
    echo   Installing ilspycmd...
    dotnet tool install -g ilspycmd
) else (
    echo   [WARNING] Dotnet not found. Skipping ilspycmd installation.
)

REM --- Java decompiler ---
echo [3/4] Downloading CFR Java Decompiler...
if not exist "tools\bin" mkdir "tools\bin"
powershell -Command "Invoke-WebRequest -Uri 'https://www.benf.org/other/cfr/cfr-0.152.jar' -OutFile 'tools\bin\cfr.jar'"

REM --- Claude Code skills marketplace ---
echo [4/4] Installing Claude Code agent skills...
where claude >nul 2>&1
if %errorlevel% equ 0 (
    claude /plugin marketplace add anthropics/skills 2>nul
    if %errorlevel% equ 0 (
        echo   Claude skills marketplace installed.
    ) else (
        echo   [INFO] Could not auto-install via CLI. Run inside Claude Code:
        echo          /plugin marketplace add anthropics/skills
    )
) else (
    echo   [INFO] Claude Code CLI not found. To enable agent skill routing,
    echo          open Claude Code and run:
    echo          /plugin marketplace add anthropics/skills
)

echo.
echo === Setup complete. ===
