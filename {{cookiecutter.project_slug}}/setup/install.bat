@echo off
echo === Installing required dependencies for codebase analysis ===

REM --- Python dependencies ---
echo [1/4] Installing Python packages...
REM uncompyle6: .pyc decompilation for Python <=3.8
REM decompyle3: .pyc decompilation for Python 3.9-3.11 (fork of uncompyle6)
pip install datasketch uncompyle6 decompyle3
if %errorlevel% neq 0 (
    echo [ERROR] pip install failed. Ensure Python and pip are on PATH.
    exit /b 1
)

REM --- .NET / VB.NET decompiler (optional) ---
echo [2/4] Checking for .NET decompiler...
dotnet --version >nul 2>&1
if %errorlevel% equ 0 (
    echo   Installing ilspycmd (supports C# and VB.NET assemblies)...
    dotnet tool install -g ilspycmd 2>nul
    if %errorlevel% neq 0 dotnet tool update -g ilspycmd
) else (
    echo   [WARNING] Dotnet not found. Skipping ilspycmd (needed for .dll/.exe C#/VB.NET).
    echo             Install from: https://dotnet.microsoft.com/download
)

REM --- Java decompilers ---
echo [3/4] Downloading Java decompilers...
if not exist "tools\bin" mkdir "tools\bin"

REM CFR — primary Java decompiler (best for modern Java/Kotlin bytecode)
echo   Downloading CFR 0.152...
powershell -Command "Invoke-WebRequest -Uri 'https://github.com/leibnitz27/cfr/releases/download/0.152/cfr-0.152.jar' -OutFile 'tools\bin\cfr.jar'" 2>nul
if %errorlevel% neq 0 echo   [WARNING] CFR download failed. Retry: https://github.com/leibnitz27/cfr/releases

REM Procyon — alternative Java decompiler (better for older .class files and enum handling)
echo   Downloading Procyon 0.6.0...
powershell -Command "Invoke-WebRequest -Uri 'https://github.com/mstrobel/procyon/releases/download/v0.6.0/procyon-decompiler-0.6.0.jar' -OutFile 'tools\bin\procyon.jar'" 2>nul
if %errorlevel% neq 0 echo   [WARNING] Procyon download failed. Retry: https://github.com/mstrobel/procyon/releases

REM --- Claude Code skills marketplace ---
echo [4/4] Installing Claude Code agent skills...
where claude >nul 2>&1
if %errorlevel% equ 0 (
    claude plugin marketplace add anthropics/skills 2>nul
    if %errorlevel% equ 0 (
        echo   Claude skills marketplace installed.
    ) else (
        echo   [INFO] Could not auto-install via CLI. Run manually:
        echo          claude plugin marketplace add anthropics/skills
    )
) else (
    echo   [INFO] Claude Code CLI not found. To enable agent skill routing,
    echo          run: claude plugin marketplace add anthropics/skills
)

echo.
echo === Setup complete. ===
