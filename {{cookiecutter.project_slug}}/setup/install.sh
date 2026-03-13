#!/bin/bash
set -e

echo "=== Installing required dependencies for codebase analysis ==="

# --- Python dependencies ---
echo "[1/4] Installing Python packages..."
pip install datasketch uncompyle6

# --- .NET decompiler (optional) ---
echo "[2/4] Checking for .NET decompiler..."
if command -v dotnet &> /dev/null; then
    echo "  Installing ilspycmd..."
    dotnet tool install -g ilspycmd
else
    echo "  [WARNING] Dotnet not found. Skipping ilspycmd."
fi

# --- Java decompiler ---
echo "[3/4] Downloading CFR Java Decompiler..."
mkdir -p tools/bin
curl -fsSL https://www.benf.org/other/cfr/cfr-0.152.jar -o tools/bin/cfr.jar

# --- Claude Code skills marketplace ---
echo "[4/4] Installing Claude Code agent skills..."
if command -v claude &> /dev/null; then
    # Add the Anthropic skills marketplace so the skill-creator and other
    # document-skills (skill-creator, etc.) are available during agent runs.
    claude /plugin marketplace add anthropics/skills 2>/dev/null \
        && echo "  Claude skills marketplace installed." \
        || echo "  [INFO] Could not auto-install via CLI. Run inside Claude Code: /plugin marketplace add anthropics/skills"
else
    echo "  [INFO] Claude Code CLI not found. To enable agent skill routing, open Claude Code and run:"
    echo "         /plugin marketplace add anthropics/skills"
fi

echo ""
echo "=== Setup complete. ==="
