#!/bin/bash
set -e

echo "=== Installing required dependencies for codebase analysis ==="

# --- Python dependencies ---
echo "[1/4] Installing Python packages..."
# uncompyle6: .pyc decompilation for Python <=3.8
# decompyle3: .pyc decompilation for Python 3.9-3.11 (fork of uncompyle6)
pip install datasketch uncompyle6 decompyle3

# --- .NET / VB.NET decompiler (optional) ---
echo "[2/4] Checking for .NET decompiler..."
if command -v dotnet &> /dev/null; then
    echo "  Installing ilspycmd (supports C# and VB.NET assemblies)..."
    dotnet tool install -g ilspycmd 2>/dev/null \
        || dotnet tool update -g ilspycmd
else
    echo "  [WARNING] Dotnet not found. Skipping ilspycmd (needed for .dll/.exe C#/VB.NET)."
    echo "            Install from: https://dotnet.microsoft.com/download"
fi

# --- Java decompilers ---
echo "[3/4] Downloading Java decompilers..."
mkdir -p tools/bin

# CFR — primary Java decompiler (best for modern Java/Kotlin bytecode)
echo "  Downloading CFR 0.152..."
curl -fsSL "https://github.com/leibnitz27/cfr/releases/download/0.152/cfr-0.152.jar" \
    -o tools/bin/cfr.jar \
    || echo "  [WARNING] CFR download failed. Retry: https://github.com/leibnitz27/cfr/releases"

# Procyon — alternative Java decompiler (better for older .class files and enum handling)
echo "  Downloading Procyon 0.6.0..."
curl -fsSL "https://github.com/mstrobel/procyon/releases/download/v0.6.0/procyon-decompiler-0.6.0.jar" \
    -o tools/bin/procyon.jar \
    || echo "  [WARNING] Procyon download failed. Retry: https://github.com/mstrobel/procyon/releases"

# --- Claude Code skills marketplace ---
echo "[4/4] Installing Claude Code agent skills..."
if command -v claude &> /dev/null; then
    claude plugin marketplace add anthropics/skills 2>/dev/null \
        && echo "  Claude skills marketplace installed." \
        || echo "  [INFO] Could not auto-install via CLI. Run manually: claude plugin marketplace add anthropics/skills"
else
    echo "  [INFO] Claude Code CLI not found. To enable agent skill routing, run:"
    echo "         claude plugin marketplace add anthropics/skills"
fi

echo ""
echo "=== Setup complete. ==="
